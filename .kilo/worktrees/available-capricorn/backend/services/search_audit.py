"""
Search Audit Logging System
Comprehensive audit trail for search queries and compliance
"""
import json
import hashlib
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from core.database import db
from core.cache import redis_client
import logging

logger = logging.getLogger(__name__)


class SearchAuditor:
    """Audit logging for search operations"""
    
    def __init__(self):
        self.audit_collection = 'search_audit_log'
        self.zero_result_collection = 'search_zero_results'
        self.interaction_collection = 'user_interactions'
    
    async def log_search(
        self,
        query: str,
        user_id: Optional[str],
        result_count: int,
        filters: Optional[Dict] = None,
        sort_by: str = 'relevance',
        page: int = 1,
        response_time_ms: int = 0,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        entities_searched: Optional[List[str]] = None
    ) -> str:
        """
        Log a search event with full context.
        
        Returns:
            Audit log ID
        """
        try:
            # Generate unique ID
            log_id = hashlib.sha256(
                f"{query}|{user_id or 'anon'}|{datetime.utcnow().isoformat()}".encode()
            ).hexdigest()[:16]
            
            audit_log = {
                'id': log_id,
                'query': query.lower().strip(),
                'user_id': user_id,
                'ip_address': ip_address,
                'user_agent': user_agent,
                'result_count': result_count,
                'filters': filters or {},
                'sort_by': sort_by,
                'page': page,
                'response_time_ms': response_time_ms,
                'zero_result': result_count == 0,
                'entities_searched': entities_searched or [],
                'timestamp': datetime.now(timezone.utc),
                'date': datetime.utcnow().strftime('%Y-%m-%d'),
                'hour': datetime.utcnow().strftime('%Y-%m-%d %H:00:00')
            }
            
            await db[self.audit_collection].insert_one(audit_log)
            
            # Track zero-result queries for content gap analysis
            if result_count == 0:
                await self._track_zero_result(query, user_id, filters)
            
            # Update hourly aggregates for fast analytics
            await self._update_hourly_aggregates(audit_log)
            
            return log_id
            
        except Exception as e:
            logger.error(f"Audit log failed: {e}")
            return ""
    
    async def _track_zero_result(self, query: str, user_id: Optional[str], filters: Dict):
        """Track zero-result queries for analysis"""
        try:
            date = datetime.utcnow().strftime('%Y-%m-%d')
            query_lower = query.lower().strip()
            
            await db[self.zero_result_collection].update_one(
                {'query': query_lower, 'date': date},
                {
                    '$inc': {'count': 1},
                    '$push': {
                        'occurrences': {
                            'user_id': user_id,
                            'filters': filters,
                            'timestamp': datetime.now(timezone.utc)
                        }
                    }
                },
                upsert=True
            )
        except Exception as e:
            logger.error(f"Zero-result tracking failed: {e}")
    
    async def _update_hourly_aggregates(self, audit_log: Dict):
        """Update hourly aggregate metrics for fast dashboard queries"""
        try:
            hour_key = audit_log['hour']
            
            await db.search_metrics_hourly.update_one(
                {'hour': hour_key},
                {
                    '$inc': {
                        'total_searches': 1,
                        'zero_results': 1 if audit_log['zero_result'] else 0,
                        'total_response_time': audit_log['response_time_ms']
                    },
                    '$addToSet': {
                        'unique_users': audit_log['user_id']
                    } if audit_log['user_id'] else {}
                },
                upsert=True
            )
        except Exception as e:
            logger.error(f"Hourly aggregate update failed: {e}")
    
    async def get_analytics(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        user_id: Optional[str] = None,
        group_by: str = 'hour'  # 'hour', 'day', 'week'
    ) -> Dict[str, Any]:
        """
        Get search analytics for reporting.
        
        Returns metrics:
        - Total searches
        - Zero-result rate
        - Avg response time
        - Top queries
        - Unique users
        """
        try:
            match_stage = {}
            if start_date or end_date:
                match_stage['timestamp'] = {}
                if start_date:
                    match_stage['timestamp']['$gte'] = start_date
                if end_date:
                    match_stage['timestamp']['$lte'] = end_date
            
            if user_id:
                match_stage['user_id'] = user_id
            
            # Main aggregation
            pipeline = [
                {'$match': match_stage},
                {'$group': {
                    '_id': None,
                    'total_searches': {'$sum': 1},
                    'unique_queries': {'$addToSet': '$query'},
                    'zero_results': {'$sum': {'$cond': ['$zero_result', 1, 0]}},
                    'total_response_time': {'$sum': '$response_time_ms'},
                    'unique_users': {'$addToSet': '$user_id'},
                    'by_entity': {'$push': '$entities_searched'}
                }},
                {'$project': {
                    '_id': 0,
                    'total_searches': 1,
                    'unique_queries': {'$size': '$unique_queries'},
                    'zero_result_count': '$zero_results',
                    'zero_result_rate': {'$divide': ['$zero_results', '$total_searches']},
                    'avg_response_time': {'$divide': ['$total_response_time', '$total_searches']},
                    'unique_users': {'$size': {'$ifNull': ['$unique_users', []]}}
                }}
            ]
            
            result = await db[self.audit_collection].aggregate(pipeline).to_list(1)
            metrics = result[0] if result else {}
            
            # Get top queries
            top_queries = await self._get_top_queries(match_stage, limit=10)
            metrics['top_queries'] = top_queries
            
            # Get zero-result queries
            zero_result_queries = await self._get_zero_result_queries(match_stage, limit=10)
            metrics['zero_result_queries'] = zero_result_queries
            
            return metrics
            
        except Exception as e:
            logger.error(f"Analytics error: {e}")
            return {}
    
    async def _get_top_queries(self, match_stage: Dict, limit: int = 10) -> List[Dict]:
        """Get most frequent search queries"""
        try:
            pipeline = [
                {'$match': match_stage},
                {'$group': {
                    '_id': '$query',
                    'count': {'$sum': 1},
                    'users': {'$addToSet': '$user_id'}
                }},
                {'$sort': {'count': -1}},
                {'$limit': limit},
                {'$project': {
                    '_id': 0,
                    'query': '$_id',
                    'count': 1,
                    'unique_users': {'$size': {'$ifNull': ['$users', []]}}
                }}
            ]
            return await db[self.audit_collection].aggregate(pipeline).to_list(limit)
        except:
            return []
    
    async def _get_zero_result_queries(self, match_stage: Dict, limit: int = 10) -> List[Dict]:
        """Get most common zero-result queries"""
        try:
            pipeline = [
                {'$match': {**match_stage, 'zero_result': True}},
                {'$group': {
                    '_id': '$query',
                    'count': {'$sum': 1},
                    'last_seen': {'$max': '$timestamp'}
                }},
                {'$sort': {'count': -1}},
                {'$limit': limit},
                {'$project': {
                    '_id': 0,
                    'query': '$_id',
                    'count': 1,
                    'last_seen': 1
                }}
            ]
            return await db[self.zero_result_collection].aggregate(pipeline).to_list(limit)
        except:
            return []
    
    async def get_user_search_history(
        self,
        user_id: str,
        limit: int = 20
    ) -> List[Dict]:
        """Get recent searches for a specific user"""
        try:
            results = await db[self.audit_collection].find(
                {'user_id': user_id}
            ).sort('timestamp', -1).limit(limit).to_list(limit)
            
            return [
                {
                    'query': r.get('query'),
                    'timestamp': r.get('timestamp'),
                    'result_count': r.get('result_count'),
                    'entities': r.get('entities_searched', [])
                }
                for r in results
            ]
        except:
            return []
    
    async def get_trending_searches(self, hours: int = 24, limit: int = 10) -> List[Dict]:
        """Get trending search queries in the last N hours"""
        try:
            since = datetime.utcnow() - timedelta(hours=hours)
            
            pipeline = [
                {'$match': {'timestamp': {'$gte': since}}},
                {'$group': {
                    '_id': '$query',
                    'count': {'$sum': 1},
                    'unique_users': {'$addToSet': '$user_id'}
                }},
                {'$sort': {'count': -1}},
                {'$limit': limit},
                {'$project': {
                    '_id': 0,
                    'query': '$_id',
                    'count': 1,
                    'unique_users': {'$size': {'$ifNull': ['$unique_users', []]}}
                }}
            ]
            
            return await db[self.audit_collection].aggregate(pipeline).to_list(limit)
        except:
            return []
    
    async def cleanup_old_logs(self, days_to_keep: int = 90):
        """Clean up audit logs older than specified days"""
        try:
            cutoff = datetime.utcnow() - timedelta(days=days_to_keep)
            
            # Delete old audit logs
            result1 = await db[self.audit_collection].delete_many(
                {'timestamp': {'$lt': cutoff}}
            )
            
            # Delete old zero-result logs
            result2 = await db[self.zero_result_collection].delete_many(
                {'timestamp': {'$lt': cutoff}}
            )
            
            logger.info(f"Cleaned up {result1.deleted_count} audit logs, {result2.deleted_count} zero-result logs")
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")


# Singleton
search_auditor = SearchAuditor()
