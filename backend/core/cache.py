"""
GCN Redis Cache Layer
Distributed caching for horizontal scaling
"""
import json
import asyncio
import logging
from typing import Any, Optional, Callable
from functools import wraps
import redis.asyncio as aioredis
from datetime import timedelta

logger = logging.getLogger(__name__)


class _NoOpRedis:
    """Safe no-op proxy for Redis when not available.
    All operations return None or do nothing."""
    
    async def get(self, *args, **kwargs):
        return None
    
    async def set(self, *args, **kwargs):
        return None
    
    async def setex(self, *args, **kwargs):
        return None
    
    async def delete(self, *args, **kwargs):
        return None
    
    async def keys(self, *args, **kwargs):
        return []
    
    async def incr(self, *args, **kwargs):
        return 0
    
    async def expire(self, *args, **kwargs):
        return None
    
    async def exists(self, *args, **kwargs):
        return False


class CacheManager:
    """
    Redis-based cache manager for GCN services.
    Supports caching, pub/sub, and distributed locks.
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379", max_connections: int = 50):
        self.redis_url = redis_url
        self.max_connections = max_connections
        self._pool: Optional[aioredis.ConnectionPool] = None
        self._client: Optional[aioredis.Redis] = None
        self._pubsub_client: Optional[aioredis.Redis] = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize Redis connection pool"""
        if self._initialized:
            return
        
        try:
            self._pool = aioredis.ConnectionPool.from_url(
                self.redis_url,
                max_connections=self.max_connections,
                decode_responses=True
            )
            self._client = aioredis.Redis(connection_pool=self._pool)
            self._pubsub_client = aioredis.Redis(connection_pool=self._pool)
            
            # Test connection
            await self._client.ping()
            self._initialized = True
            logger.info("Redis cache initialized successfully")
        except Exception as e:
            # Redis is optional in dev/preview — fall back to in-memory no-op.
            # Log at info-level to avoid alarming WARNING noise on every boot.
            logger.info(f"Redis unavailable ({e.__class__.__name__}). Running without distributed cache.")
            self._initialized = False
    
    async def close(self):
        """Close Redis connections"""
        if self._client:
            await self._client.close()
        if self._pubsub_client:
            await self._pubsub_client.close()
        if self._pool:
            await self._pool.disconnect()
        self._initialized = False
    
    @property
    def is_available(self) -> bool:
        return self._initialized and self._client is not None
    
    @property
    def redis(self):
        """Direct Redis client access for advanced operations.
        Returns _client when available, otherwise a safe no-op proxy."""
        if self.is_available:
            return self._client
        return _NoOpRedis()
    
    # ============== CACHING ==============
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.is_available:
            return None
        
        try:
            value = await self._client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        """Set value in cache with TTL (seconds)"""
        if not self.is_available:
            return False
        
        try:
            serialized = json.dumps(value, default=str)
            await self._client.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self.is_available:
            return False
        
        try:
            await self._client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False
    
    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern"""
        if not self.is_available:
            return 0
        
        try:
            keys = []
            async for key in self._client.scan_iter(match=pattern):
                keys.append(key)
            
            if keys:
                await self._client.delete(*keys)
            return len(keys)
        except Exception as e:
            logger.error(f"Cache delete pattern error: {e}")
            return 0
    
    async def increment(self, key: str, amount: int = 1) -> int:
        """Increment a counter"""
        if not self.is_available:
            return 0
        
        try:
            return await self._client.incrby(key, amount)
        except Exception as e:
            logger.error(f"Cache increment error: {e}")
            return 0
    
    # ============== PUB/SUB ==============
    
    async def publish(self, channel: str, message: dict) -> int:
        """Publish message to channel"""
        if not self.is_available:
            return 0
        
        try:
            serialized = json.dumps(message, default=str)
            return await self._client.publish(channel, serialized)
        except Exception as e:
            logger.error(f"Publish error: {e}")
            return 0
    
    async def subscribe(self, channel: str) -> Optional[aioredis.client.PubSub]:
        """Subscribe to a channel"""
        if not self.is_available:
            return None
        
        try:
            pubsub = self._pubsub_client.pubsub()
            await pubsub.subscribe(channel)
            return pubsub
        except Exception as e:
            logger.error(f"Subscribe error: {e}")
            return None
    
    # ============== RATE LIMITING ==============
    
    async def check_rate_limit(
        self, 
        key: str, 
        max_requests: int, 
        window_seconds: int
    ) -> tuple[bool, int]:
        """
        Check if request is within rate limit.
        Returns (is_allowed, remaining_requests).
        Fails OPEN when Redis is unavailable (better UX than blocking everyone).
        """
        if not self.is_available:
            # Redis down — allow request but report no remaining budget known.
            return True, max_requests
        
        try:
            current = await self._client.get(key)
            
            if current is None:
                await self._client.setex(key, window_seconds, 1)
                return True, max_requests - 1
            
            count = int(current)
            if count >= max_requests:
                return False, 0
            
            await self._client.incr(key)
            return True, max_requests - count - 1
        except Exception as e:
            logger.error(f"Rate limit check error: {e}")
            return True, max_requests
    
    # ============== DISTRIBUTED LOCKS ==============
    
    async def acquire_lock(
        self, 
        lock_name: str, 
        timeout: int = 10,
        blocking: bool = True,
        blocking_timeout: int = 5
    ) -> Optional[str]:
        """Acquire a distributed lock"""
        if not self.is_available:
            return "no-redis-lock"
        
        import uuid
        lock_value = str(uuid.uuid4())
        lock_key = f"lock:{lock_name}"
        
        try:
            if blocking:
                end_time = asyncio.get_event_loop().time() + blocking_timeout
                while asyncio.get_event_loop().time() < end_time:
                    if await self._client.set(lock_key, lock_value, ex=timeout, nx=True):
                        return lock_value
                    await asyncio.sleep(0.1)
                return None
            else:
                if await self._client.set(lock_key, lock_value, ex=timeout, nx=True):
                    return lock_value
                return None
        except Exception as e:
            logger.error(f"Lock acquire error: {e}")
            return None
    
    async def release_lock(self, lock_name: str, lock_value: str) -> bool:
        """Release a distributed lock"""
        if not self.is_available or lock_value == "no-redis-lock":
            return True
        
        lock_key = f"lock:{lock_name}"
        
        try:
            # Only release if we own the lock
            current = await self._client.get(lock_key)
            if current == lock_value:
                await self._client.delete(lock_key)
                return True
            return False
        except Exception as e:
            logger.error(f"Lock release error: {e}")
            return False
    
    # ============== SESSION MANAGEMENT ==============
    
    async def set_session(self, user_id: str, session_data: dict, ttl: int = 86400) -> bool:
        """Store user session"""
        key = f"session:{user_id}"
        return await self.set(key, session_data, ttl)
    
    async def get_session(self, user_id: str) -> Optional[dict]:
        """Get user session"""
        key = f"session:{user_id}"
        return await self.get(key)
    
    async def delete_session(self, user_id: str) -> bool:
        """Delete user session"""
        key = f"session:{user_id}"
        return await self.delete(key)
    
    # ============== METRICS ==============
    
    async def get_stats(self) -> dict:
        """Get cache statistics"""
        if not self.is_available:
            return {"status": "unavailable"}
        
        try:
            info = await self._client.info()
            return {
                "status": "available",
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory_human", "unknown"),
                "total_keys": await self._client.dbsize(),
                "hits": info.get("keyspace_hits", 0),
                "misses": info.get("keyspace_misses", 0)
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}


# Cache key generators
class CacheKeys:
    """Standardized cache key generators"""
    
    @staticmethod
    def user(user_id: str) -> str:
        return f"user:{user_id}"
    
    @staticmethod
    def user_profile(user_id: str) -> str:
        return f"profile:{user_id}"
    
    @staticmethod
    def vr_room(room_id: str) -> str:
        return f"vr_room:{room_id}"
    
    @staticmethod
    def vr_room_participants(room_id: str) -> str:
        return f"vr_room_participants:{room_id}"
    
    @staticmethod
    def active_vr_rooms() -> str:
        return "active_vr_rooms"
    
    @staticmethod
    def rate_limit(user_id: str, endpoint: str) -> str:
        return f"rate_limit:{user_id}:{endpoint}"
    
    @staticmethod
    def ws_user_connections(user_id: str) -> str:
        return f"ws_connections:{user_id}"

    @staticmethod
    def blacklisted_token(token_substring: str) -> str:
        """Blacklisted token key (store first 16 chars of token as key)"""
        return f"blacklist:{token_substring[:16] if token_substring else 'none'}"

    async def blacklist_token(self, token: str, ttl: int = 86400) -> bool:
        """Blacklist a JWT token until its natural expiry
        
        Returns True if token was blacklisted successfully.
        """
        if not self.is_available or not token:
            return False
        try:
            key = self.blacklisted_token(token)
            await self._client.setex(key, ttl, "1")
            return True
        except Exception:
            return False

    async def is_token_blacklisted(self, token: str) -> bool:
        """Check if a JWT token has been blacklisted"""
        if not self.is_available or not token:
            # Fallback to MongoDB if Redis unavailable
            from core.database import db
            try:
                token_prefix = token[:16] if token else ""
                doc = await db.token_blacklist.find_one({"token_prefix": token_prefix})
                return doc is not None
            except Exception:
                return False
        try:
            key = self.blacklisted_token(token)
            return await self._client.exists(key) > 0
        except Exception:
            return False


async def blacklist_token_mongo(token: str, ttl: int = 86400) -> bool:
    """Blacklist a JWT token in MongoDB as fallback when Redis is down."""
    from core.database import db
    from datetime import datetime, timezone, timedelta
    try:
        token_prefix = token[:16] if token else ""
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl)
        await db.token_blacklist.insert_one({
            "token_prefix": token_prefix,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": expires_at.isoformat()
        })
        # Create TTL index if not exists
        try:
            await db.token_blacklist.create_index("expires_at", expireAfterSeconds=0)
        except Exception:
            pass
        return True
    except Exception:
        return False


def cached(ttl: int = 300, key_builder: Callable = None):
    """
    Decorator for caching async function results.
    
    Usage:
        @cached(ttl=60, key_builder=lambda user_id: f"user:{user_id}")
        async def get_user(user_id: str):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get cache manager from first arg if it's self with cache_manager
            cache_manager = None
            if args and hasattr(args[0], 'cache_manager'):
                cache_manager = args[0].cache_manager
            
            if not cache_manager or not cache_manager.is_available:
                return await func(*args, **kwargs)
            
            # Build cache key
            if key_builder:
                cache_key = key_builder(*args[1:], **kwargs)
            else:
                cache_key = f"{func.__module__}:{func.__name__}:{args[1:]}:{kwargs}"
            
            # Try cache
            cached_value = await cache_manager.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Cache result
            if result is not None:
                await cache_manager.set(cache_key, result, ttl)
            
            return result
        return wrapper
    return decorator


# Global cache manager instance
cache_manager = CacheManager()

# For backwards compatibility - redis_client is the cache manager's client
redis_client = cache_manager
