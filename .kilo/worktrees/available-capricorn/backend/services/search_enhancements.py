"""
Enterprise Search Enhancements for GCN
Adds fuzzy matching, faceted navigation, personalization, RBAC, and audit logging
"""
import json
import hashlib
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import re

from core.cache import redis_client
from core.database import db
from core.rbac import get_user_roles, has_permission


class SearchEnhancements:
    """Enterprise search enhancements"""
    
    def __init__(self, search_service):
        self.search_service = search_service
    
    # ============== FUZZY MATCHING ENHANCEMENTS ==============
    
    def generate_ngrams(self, text: str, min_length: int = 2, max_length: int = 5) -> List[str]:
        """
        Generate n-grams from text for fuzzy matching.
        Supports partial word matching and typo tolerance.
        """
        if not text:
            return []
        
        text = text.lower().strip()
        ngrams = []
        
        # Generate n-grams of varying lengths
        for n in range(min_length, min(max_length + 1, len(text) + 1)):
            for i in range(len(text) - n + 1):
                ngrams.append(text[i:i+n])
        
        return list(set(ngrams))
    
    def generate_phonetic(self, text: str) -> List[str]:
        """
        Generate phonetic codes using Soundex algorithm.
        Helps match names with similar pronunciation.
        """
        if not text:
            return []
        
        def soundex(word: str) -> str:
            """Soundex algorithm for phonetic matching"""
            if not word:
                return "0000"
            
            word = word.upper()
            soundex_code = word[0]
            
            # Mapping of letters to Soundex digits
            mapping = {
                'BFPV': '1', 'CGJKQSXZ': '2', 'DT': '3',
                'L': '4', 'MN': '5', 'R': '6'
            }
            
            # Convert rest of word
            for char in word[1:]:
                for letters, digit in mapping.items():
                    if char in letters:
                        if digit != soundex_code[-1] if soundex_code else True:
                            soundex_code += digit
                        break
            
            # Pad with zeros and truncate
            soundex_code = soundex_code.ljust(4, '0')[:4]
            return soundex_code
        
        words = text.split()
        return [soundex(w) for w in words if w]
    
    def expand_query_with_synonyms(self, query: str, language: str = 'en') -> List[str]:
        """
        Expand search query with synonyms.
        Improves recall for common terms.
        """
        # Simple synonym dictionary - can be expanded with WordNet or custom thesaurus
        synonym_map = {
            'en': {
                'create': ['build', 'make', 'develop', 'design'],
                'help': ['assist', 'support', 'aid', 'guide'],
                'learn': ['study', 'understand', 'master', 'explore'],
                'connect': ['link', 'join', 'network', 'engage'],
                'find': ['search', 'discover', 'locate', 'seek'],
                'best': ['top', 'greatest', 'finest', 'excellent'],
                'new': ['recent', 'latest', 'fresh', 'modern'],
                'fast': ['quick', 'rapid', 'speedy', 'instant'],
                'big': ['large', 'huge', 'major', 'significant'],
                'small': ['little', 'tiny', 'minor', 'compact']
            }
        }
        
        synonyms = []
        query_lower = query.lower()
        words = query_lower.split()
        
        for word in words:
            if word in synonym_map.get(language, {}):
                synonyms.extend(synonym_map[language][word])
        
        # Add original query terms
        all_terms = words + synonyms
        return list(set(all_terms))
    
    # ============== FACETED NAVIGATION ==============
    
    def get_available_facets(self, entity_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Get available facets for filtering.
        Returns facet definitions with counts.
        """
        facet_definitions = {
            'users': [
                {'field': 'sector', 'type': 'string', 'label': 'Sector'},
                {'field': 'country', 'type': 'string', 'label': 'Country'},
                {'field': 'trust_tier', 'type': 'string', 'label': 'Trust Tier'},
                {'field': 'is_verified', 'type': 'bool', 'label': 'Verified'},
                {'field': 'visibility', 'type': 'string', 'label': 'Visibility'}
            ],
            'solutions': [
                {'field': 'sector', 'type': 'string', 'label': 'Sector'},
                {'field': 'status', 'type': 'string', 'label': 'Status'},
                {'field': 'tags', 'type': 'string[]', 'label': 'Tags'},
                {'field': 'visibility', 'type': 'string', 'label': 'Visibility'},
                {'field': 'is_featured', 'type': 'bool', 'label': 'Featured'}
            ],
            'events': [
                {'field': 'event_type', 'type': 'string', 'label': 'Event Type'},
                {'field': 'country', 'type': 'string', 'label': 'Country'},
                {'field': 'tags', 'type': 'string[]', 'label': 'Tags'},
                {'field': 'visibility', 'type': 'string', 'label': 'Visibility'}
            ],
            'posts': [
                {'field': 'tags', 'type': 'string[]', 'label': 'Hashtags'},
                {'field': 'visibility', 'type': 'string', 'label': 'Visibility'}
            ],
            'council_rooms': [
                {'field': 'sector', 'type': 'string', 'label': 'Sector'},
                {'field': 'status', 'type': 'string', 'label': 'Status'},
                {'field': 'visibility', 'type': 'string', 'label': 'Visibility'}
            ],
            'missions': [
                {'field': 'sector', 'type': 'string', 'label': 'Sector'},
                {'field': 'status', 'type': 'string', 'label': 'Status'},
                {'field': 'skills_required', 'type': 'string[]', 'label': 'Skills Required'},
                {'field': 'visibility', 'type': 'string', 'label': 'Visibility'}
            ],
            'hubs': [
                {'field': 'sector', 'type': 'string', 'label': 'Sector'},
                {'field': 'country', 'type': 'string', 'label': 'Country'},
                {'field': 'topics', 'type': 'string[]', 'label': 'Topics'},
                {'field': 'visibility', 'type': 'string', 'label': 'Visibility'}
            ]
        }
        
        if entity_type:
            return {entity_type: facet_definitions.get(entity_type, [])}
        return facet_definitions
    
    async def get_facet_counts(
        self,
        entity_type: str,
        facet_field: str,
        query: Optional[str] = None,
        filters: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """
        Get counts for a specific facet field.
        Used for building faceted navigation UI.
        """
        try:
            if not self.search_service._initialized:
                return []
            
            # Build search parameters
            search_params = {
                'q': query or '*',
                'per_page': 0,  # We only want facets
                'facet_by': facet_field,
                'filter_by': 'visibility:public'
            }
            
            # Add additional filters
            if filters:
                filter_parts = ['visibility:public']
                for key, value in filters.items():
                    if key != facet_field and value:
                        if isinstance(value, list):
                            filter_parts.append(f"({key}:[{' OR '.join(value)}])")
                        else:
                            filter_parts.append(f"{key}:{value}")
                search_params['filter_by'] = ' && '.join(filter_parts)
            
            result = self.search_service.client.collections[entity_type].documents.search(search_params)
            
            facets = []
            if result.get('facets') and facet_field in result['facets']:
                for facet in result['facets'][facet_field]:
                    facets.append({
                        'value': facet['value'],
                        'count': facet['count'],
                        'selected': filters.get(facet_field) == facet['value'] if filters else False
                    })
            
            return facets
            
        except Exception as e:
            logger.error(f"Facet error for {entity_type}.{facet_field}: {e}")
            return []
    
    # ============== PERSONALIZED RANKING ==============
    
    async def calculate_personalization_score(
        self,
        document: Dict,
        user_id: str,
        user_profile: Optional[Dict] = None
    ) -> float:
        """
        Calculate personalization boost for a document based on user behavior.
        Factors: connections, shared hubs, skills match, past interactions.
        """
        boost = 0.0
        
        try:
            if not user_id:
                return 0.0
            
            # Get user profile if not provided
            if not user_profile:
                user_profile = await db.users.find_one({'_id': user_id})
                if not user_profile:
                    return 0.0
            
            entity_type = document.get('entity_type')
            
            # User connection boost (if document is a user)
            if entity_type == 'users':
                # Check if users are connected
                connection = await db.connections.find_one({
                    '$or': [
                        {'user_id': user_id, 'connection_id': document['id']},
                        {'user_id': document['id'], 'connection_id': user_id}
                    ],
                    'status': 'accepted'
                })
                if connection:
                    boost += 10.0  # Strong boost for connections
            
            # Hub membership boost
            if 'hub_id' in document:
                hub_membership = await db.hub_members.find_one({
                    'hub_id': document['hub_id'],
                    'user_id': user_id,
                    'status': 'active'
                })
                if hub_membership:
                    boost += 5.0  # Medium boost for shared hub
            
            # Skills match (for solutions/missions)
            if entity_type in ['solutions', 'missions'] and 'skills_required' in document:
                user_skills = set(user_profile.get('skills', []))
                required_skills = set(document.get('skills_required', []))
                if user_skills and required_skills:
                    match_ratio = len(user_skills & required_skills) / len(required_skills)
                    boost += match_ratio * 5.0
            
            # Sector preference boost
            if 'sector' in document and document['sector']:
                user_sector = user_profile.get('sector')
                if user_sector and document['sector'] == user_sector:
                    boost += 3.0
            
            # Past interaction boost
            interaction = await db.user_interactions.find_one({
                'user_id': user_id,
                'target_type': entity_type,
                'target_id': document['id']
            })
            if interaction:
                # Boost based on interaction type
                action_weights = {
                    'view': 1.0,
                    'like': 2.0,
                    'comment': 3.0,
                    'bookmark': 4.0,
                    'collaborate': 5.0
                }
                boost += action_weights.get(interaction.get('action'), 0) * 0.5
            
        except Exception as e:
            logger.error(f"Personalization error: {e}")
        
        return boost
    
    # ============== ROLE-BASED ACCESS CONTROL ==============
    
    async def apply_rbac_filters(self, user_id: str, entity_type: str, base_filters: Dict) -> Dict:
        """
        Apply RBAC-based filtering to search results.
        Restricts results based on user roles and permissions.
        """
        try:
            # Get user roles
            user_roles = get_user_roles(user_id)
            
            # Admin can see everything
            if 'admin' in user_roles:
                return base_filters
            
            # Role-based visibility rules
            role_filters = []
            
            # Regular users see public content
            role_filters.append({'visibility': 'public'})
            
            # Hub members can see hub-private content for their hubs
            if entity_type in ['solutions', 'missions', 'events']:
                # Get user's hub memberships
                user_hubs = await db.hub_members.find(
                    {'user_id': user_id, 'status': 'active'}
                ).to_list(None)
                hub_ids = [h['hub_id'] for h in user_hubs]
                if hub_ids:
                    role_filters.append({'hub_id': {'$in': hub_ids}, 'visibility': 'hub-private'})
            
            # Combine with base filters
            if base_filters:
                if '$and' not in base_filters:
                    base_filters = {'$and': [base_filters]}
                base_filters['$and'].append({'$or': role_filters})
            else:
                base_filters = {'$or': role_filters}
            
            return base_filters
            
        except Exception as e:
            logger.error(f"RBAC filter error: {e}")
            return base_filters or {}
    
    # ============== AUDIT LOGGING ==============
    
    async def log_search_event(
        self,
        query: str,
        user_id: Optional[str],
        result_count: int,
        filters: Optional[Dict] = None,
        sort_by: str = 'relevance',
        page: int = 1,
        response_time_ms: int = 0,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """
        Comprehensive audit logging for search queries.
        Tracks for compliance, analytics, and security monitoring.
        """
        try:
            audit_log = {
                'id': str(hashlib.sha256(f"{query}{datetime.utcnow().isoformat()}".encode()).hexdigest()[:16]),
                'query': query,
                'user_id': user_id,
                'ip_address': ip_address,
                'user_agent': user_agent,
                'result_count': result_count,
                'filters': filters or {},
                'sort_by': sort_by,
                'page': page,
                'response_time_ms': response_time_ms,
                'zero_result': result_count == 0,
                'timestamp': datetime.utcnow(timezone.utc),
                'date': datetime.utcnow().strftime('%Y-%m-%d'),
                'hour': datetime.utcnow().strftime('%Y-%m-%d %H:00:00')
            }
            
            await db.search_audit_log.insert_one(audit_log)
            
            # Also track zero-result queries separately
            if result_count == 0:
                await db.search_zero_results.update_one(
                    {'query': query.lower().strip(), 'date': audit_log['date']},
                    {
                        '$inc': {'count': 1},
                        '$push': {'occurrences': {'user_id': user_id, 'timestamp': audit_log['timestamp']}}
                    },
                    upsert=True
                )
                
        except Exception as e:
            logger.error(f"Audit log error: {e}")
    
    async def get_search_analytics(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get search analytics for admin dashboard.
        Returns metrics: total searches, top queries, zero-result rate, etc.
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
            
            pipeline = [
                {'$match': match_stage},
                {'$group': {
                    '_id': None,
                    'total_searches': {'$sum': 1},
                    'unique_queries': {'$addToSet': '$query'},
                    'zero_results': {'$sum': {'$cond': ['$zero_result', 1, 0]}},
                    'avg_response_time': {'$avg': '$response_time_ms'},
                    'unique_users': {'$addToSet': '$user_id'}
                }},
                {'$project': {
                    '_id': 0,
                    'total_searches': 1,
                    'unique_queries': {'$size': '$unique_queries'},
                    'zero_result_count': '$zero_results',
                    'zero_result_rate': {'$divide': ['$zero_results', '$total_searches']},
                    'avg_response_time': 1,
                    'unique_users': {'$size': '$unique_users'}
                }}
            ]
            
            result = await db.search_audit_log.aggregate(pipeline).to_list(1)
            return result[0] if result else {}
            
        except Exception as e:
            logger.error(f"Analytics error: {e}")
            return {}
    
    # ============== PERFORMANCE OPTIMIZATION ==============
    
    def get_cache_key(self, query: str, entity_type: Optional[str], filters: Dict, user_id: Optional[str]) -> str:
        """
        Generate cache key for search results.
        Includes user context for personalized caching.
        """
        key_parts = [
            query.lower().strip(),
            entity_type or 'all',
            str(sorted(filters.items())) if filters else 'no-filters',
            user_id or 'anon'
        ]
        key_str = '|'.join(key_parts)
        return f"search:v2:{hashlib.sha256(key_str.encode()).hexdigest()[:16]}"
    
    async def get_cached_results(self, cache_key: str) -> Optional[Dict]:
        """Get cached search results from Redis"""
        try:
            if redis_client:
                cached = await redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
        except:
            pass
        return None
    
    async def set_cached_results(self, cache_key: str, results: Dict, ttl: int = 300):
        """Cache search results with TTL"""
        try:
            if redis_client:
                await redis_client.setex(cache_key, ttl, json.dumps(results))
        except:
            pass
    
    def should_cache(self, query: str, result_count: int) -> bool:
        """
        Determine if search results should be cached.
        Cache popular queries, skip zero-result queries.
        """
        # Don't cache zero-result queries (they become stale quickly)
        if result_count == 0:
            return False
        
        # Cache queries longer than 3 characters
        if len(query) < 3:
            return False
        
        return True


# Singleton instance
search_enhancements = None

def get_search_enhancements(search_service) -> SearchEnhancements:
    """Get or create search enhancements instance"""
    global search_enhancements
    if search_enhancements is None:
        search_enhancements = SearchEnhancements(search_service)
    return search_enhancements
