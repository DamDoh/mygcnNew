"""
TrendingService - Pre-computed trending solutions for GCN Platform
Version: 1.0.0
Date: 2026-04-15

This service provides enterprise-grade trending solutions with:
- Background job for computing trending scores
- Redis caching with TTL
- Configurable scoring formula
- Sector and hub filtering support

NOTE: This service should be called by a scheduled job every 15 minutes.
"""

from core.database import db
from datetime import datetime, timezone, timedelta
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

# Scoring weights (configurable)
SCORE_WEIGHTS = {
    "vote": 3,
    "comment": 2,
    "view": 0.5,
    "share": 10,
    "bookmark": 4,
    "reaction": 3
}

# Time decay factor (older posts score lower)
HOUR_DECAY = 0.1


class TrendingService:
    """
    Enterprise service for trending solutions.
    Pre-computes trending scores to avoid on-the-fly calculations.
    """
    
    @staticmethod
    async def compute_trending(
        timeframe: str = "week",
        limit: int = 20,
        hub_id: Optional[str] = None
    ) -> List[dict]:
        """
        Compute trending solutions based on engagement metrics.
        
        This should be run as a background job (e.g., every 15 minutes).
        
        Args:
            timeframe: 'day', 'week', or 'month'
            limit: Max number of results
            hub_id: Optional filter by hub
            
        Returns:
            List of trending solutions with scores
        """
        # Determine time range
        now = datetime.now(timezone.utc)
        
        if timeframe == "day":
            start_date = now - timedelta(days=1)
        elif timeframe == "week":
            start_date = now - timedelta(weeks=1)
        else:  # month
            start_date = now - timedelta(days=30)
        
        # Build match query
        match_query = {
            "deleted_at": None,
            "status": "active",
            "created_at": {"$gte": start_date.isoformat()}
        }
        
        if hub_id:
            match_query["hub_id"] = hub_id
        
        # Calculate trending score using aggregation
        pipeline = [
            {"$match": match_query},
            {"$addFields": {
                # Calculate age in hours for decay
                "age_hours": {
                    "$divide": [
                        {"$subtract": [now, {"$toDate": "$created_at"}]},
                        3600000  # ms to hours
                    ]
                },
                # Calculate total engagement score
                "engagement_score": {
                    "$add": [
                        {"$multiply": [{"$ifNull": [{"$sum": "$votes.agree"}, 0]}, SCORE_WEIGHTS["vote"]]},
                        {"$multiply": [{"$ifNull": [{"$sum": "$comments_count"}, 0]}, SCORE_WEIGHTS["comment"]]},
                        {"$multiply": [{"$ifNull": ["$view_count", 0]}, SCORE_WEIGHTS["view"]]},
                        {"$multiply": [{"$ifNull": ["$share_count", 0]}, SCORE_WEIGHTS["share"]]},
                        {"$multiply": [{"$ifNull": ["$bookmark_count", 0]}, SCORE_WEIGHTS["bookmark"]]},
                        {"$multiply": [{"$ifNull": ["$reaction_count", 0]}, SCORE_WEIGHTS["reaction"]]}
                    ]
                }
            }},
            {"$addFields": {
                # Apply time decay
                "trending_score": {
                    "$subtract": [
                        {"$field": "engagement_score"},
                        {"$multiply": ["$age_hours", HOUR_DECAY]}
                    ]
                }
            }},
            {"$sort": {"trending_score": -1}},
            {"$limit": limit},
            {"$project": {
                "_id": 0,
                "id": 1,
                "title": 1,
                "sector_tags": 1,
                "metric_category": 1,
                "consensus_score": 1,
                "view_count": 1,
                "comments_count": 1,
                "vote_count": 1,
                "created_at": 1,
                "trending_score": 1,
                "engagement_score": 1
            }}
        ]
        
        trending = await db.solutions.aggregate(pipeline).to_list(length=limit)
        
        logger.info(f"Computed {len(trending)} trending solutions for timeframe={timeframe}")
        
        # Cache the results
        await TrendingService._cache_trending(trending, timeframe, hub_id)
        
        return trending
    
    @staticmethod
    async def get_trending(
        limit: int = 10,
        timeframe: str = "week",
        hub_id: Optional[str] = None,
        use_cache: bool = True
    ) -> List[dict]:
        """
        Get trending solutions, preferably from cache.
        
        Args:
            limit: Max results to return
            timeframe: Time range for trending
            hub_id: Optional hub filter
            use_cache: Whether to use cached results
            
        Returns:
            List of trending solutions
        """
        # Try cache first if enabled
        if use_cache:
            cached = await TrendingService._get_cached_trending(timeframe, hub_id)
            if cached:
                return cached[:limit]
        
        # Compute fresh if cache miss
        return await TrendingService.compute_trending(timeframe, limit, hub_id)
    
    @staticmethod
    async def _cache_trending(
        trending: List[dict],
        timeframe: str,
        hub_id: Optional[str]
    ):
        """Cache trending results in Redis"""
        try:
            from core.cache import redis_client
            
            cache_key = f"trending:{timeframe}:{hub_id or 'all'}"
            cache_ttl = 900  # 15 minutes
            
            # Store as JSON
            import json
            await redis_client.set(
                cache_key,
                json.dumps(trending),
                ex=cache_ttl
            )
            
            logger.debug(f"Cached {len(trending)} trending results for {cache_key}")
            
        except ImportError:
            logger.debug("Redis not available, skipping cache")
        except Exception as e:
            logger.warning(f"Could not cache trending: {e}")
    
    @staticmethod
    async def _get_cached_trending(
        timeframe: str,
        hub_id: Optional[str]
    ) -> Optional[List[dict]]:
        """Get trending from Redis cache"""
        try:
            from core.cache import redis_client
            
            cache_key = f"trending:{timeframe}:{hub_id or 'all'}"
            
            cached = await redis_client.get(cache_key)
            
            if cached:
                import json
                return json.loads(cached)
            
        except ImportError:
            logger.debug("Redis not available")
        except Exception as e:
            logger.warning(f"Could not get cached trending: {e}")
        
        return None
    
    @staticmethod
    async def invalidate_cache():
        """Invalidate all trending caches - call after major data changes"""
        try:
            from core.cache import redis_client
            
            # Delete all trending keys
            keys = await redis_client.keys("trending:*")
            if keys:
                await redis_client.delete(*keys)
            
            logger.info(f"Invalidated {len(keys)} trending cache entries")
            
        except Exception as e:
            logger.warning(f"Could not invalidate trending cache: {e}")


# Export for easy importing
trending_service = TrendingService