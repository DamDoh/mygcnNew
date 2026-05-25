"""
Advanced Caching Strategies for GCN
CDN integration, cache invalidation, and performance optimization
"""
import logging
import hashlib
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone, timedelta
import httpx

from core.cache import cache_manager

logger = logging.getLogger(__name__)

class CDNManager:
    """
    Content Delivery Network integration for static asset delivery
    """

    def __init__(self, cdn_base_url: str = None, provider: str = "cloudflare"):
        self.cdn_base_url = cdn_base_url or "https://cdn.gcn.com"
        self.provider = provider
        self.purge_queue: List[str] = []

    async def get_asset_url(self, asset_path: str, version: str = None) -> str:
        """
        Get CDN URL for asset with optional versioning

        Args:
            asset_path: Path to asset (e.g., "/static/js/app.js")
            version: Asset version for cache busting

        Returns:
            Full CDN URL
        """
        if version:
            # Add version as query parameter for cache busting
            asset_path += f"?v={version}"

        return f"{self.cdn_base_url}{asset_path}"

    async def purge_asset(self, asset_path: str):
        """
        Purge asset from CDN cache

        Args:
            asset_path: Path to asset to purge
        """
        try:
            if self.provider == "cloudflare":
                await self._purge_cloudflare([asset_path])
            elif self.provider == "cloudfront":
                await self._purge_cloudfront([asset_path])
            elif self.provider == "fastly":
                await self._purge_fastly([asset_path])
            else:
                logger.warning(f"CDN purge not implemented for provider: {self.provider}")

        except Exception as e:
            logger.error(f"Failed to purge CDN cache for {asset_path}: {e}")

    async def purge_multiple(self, asset_paths: List[str]):
        """
        Purge multiple assets from CDN cache

        Args:
            asset_paths: List of asset paths to purge
        """
        if not asset_paths:
            return

        try:
            if self.provider == "cloudflare":
                await self._purge_cloudflare(asset_paths)
            elif self.provider == "cloudfront":
                await self._purge_cloudfront(asset_paths)
            elif self.provider == "fastly":
                await self._purge_fastly(asset_paths)
            else:
                logger.warning(f"CDN purge not implemented for provider: {self.provider}")

        except Exception as e:
            logger.error(f"Failed to purge CDN cache for {len(asset_paths)} assets: {e}")

    async def _purge_cloudflare(self, urls: List[str]):
        """Purge Cloudflare cache"""
        zone_id = os.environ.get("CLOUDFLARE_ZONE_ID")
        api_token = os.environ.get("CLOUDFLARE_API_TOKEN")

        if not zone_id or not api_token:
            logger.warning("Cloudflare credentials not configured")
            return

        full_urls = [f"{self.cdn_base_url}{url}" for url in urls]

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"https://api.cloudflare.com/client/v4/zones/{zone_id}/purge_cache",
                headers={
                    "Authorization": f"Bearer {api_token}",
                    "Content-Type": "application/json"
                },
                json={"files": full_urls},
                timeout=10.0
            )

            if response.status_code == 200:
                logger.info(f"Purged {len(urls)} assets from Cloudflare CDN")
            else:
                logger.error(f"Cloudflare purge failed: {response.text}")

    async def _purge_cloudfront(self, paths: List[str]):
        """Purge AWS CloudFront cache"""
        # Implementation would use boto3
        logger.info(f"CloudFront purge not implemented yet for {len(paths)} paths")

    async def _purge_fastly(self, urls: List[str]):
        """Purge Fastly cache"""
        # Implementation would use Fastly API
        logger.info(f"Fastly purge not implemented yet for {len(urls)} URLs")

class AdvancedCacheManager:
    """
    Advanced caching with cache warming, predictive caching, and invalidation strategies
    """

    def __init__(self):
        self.cache_warmers: Dict[str, callable] = {}
        self.invalidation_rules: Dict[str, List[str]] = {}
        self.cdn_manager = CDNManager()

    async def setup_cache_warmer(self, cache_key: str, warmer_func: callable):
        """
        Set up cache warming for frequently accessed data

        Args:
            cache_key: Cache key to warm
            warmer_func: Function that populates the cache
        """
        self.cache_warmers[cache_key] = warmer_func

    async def warm_cache(self, cache_key: str):
        """Warm a specific cache entry"""
        if cache_key in self.cache_warmers:
            try:
                await self.cache_warmers[cache_key]()
                logger.info(f"Cache warmed: {cache_key}")
            except Exception as e:
                logger.error(f"Cache warming failed for {cache_key}: {e}")

    async def warm_all_caches(self):
        """Warm all configured caches"""
        for cache_key in self.cache_warmers:
            await self.warm_cache(cache_key)

    async def setup_invalidation_rule(self, trigger_pattern: str, cache_keys: List[str]):
        """
        Set up cache invalidation rules

        Args:
            trigger_pattern: Pattern that triggers invalidation (e.g., "user:*")
            cache_keys: Cache keys to invalidate when pattern matches
        """
        self.invalidation_rules[trigger_pattern] = cache_keys

    async def invalidate_by_pattern(self, trigger_key: str):
        """
        Invalidate caches based on trigger pattern

        Args:
            trigger_key: Key that matches invalidation patterns
        """
        invalidated = []

        for pattern, cache_keys in self.invalidation_rules.items():
            if self._matches_pattern(trigger_key, pattern):
                for cache_key in cache_keys:
                    await cache_manager.delete(cache_key)
                    invalidated.append(cache_key)

                # Also purge from CDN if it's an asset
                if pattern.startswith("asset:"):
                    asset_path = trigger_key.replace("asset:", "")
                    await self.cdn_manager.purge_asset(asset_path)

        if invalidated:
            logger.info(f"Invalidated caches: {invalidated}")

    def _matches_pattern(self, key: str, pattern: str) -> bool:
        """Check if key matches invalidation pattern"""
        if pattern.endswith("*"):
            prefix = pattern[:-1]
            return key.startswith(prefix)
        return key == pattern

    async def get_with_fallback(self, key: str, fallback_func: callable, ttl: int = 300):
        """
        Get from cache with fallback computation

        Args:
            key: Cache key
            fallback_func: Function to compute value if not cached
            ttl: Time to live for cache entry

        Returns:
            Cached or computed value
        """
        # Try cache first
        cached = await cache_manager.get(key)
        if cached is not None:
            return cached

        # Compute fallback
        try:
            value = await fallback_func()
            # Cache the result
            await cache_manager.set(key, value, ttl)
            return value
        except Exception as e:
            logger.error(f"Fallback computation failed for {key}: {e}")
            # Return None or default value
            return None

    async def get_or_compute(self, key: str, compute_func: callable, ttl: int = 300, force_refresh: bool = False):
        """
        Advanced cache get with computation and optional refresh

        Args:
            key: Cache key
            compute_func: Function to compute value
            ttl: Time to live
            force_refresh: Force cache refresh

        Returns:
            Cached or computed value
        """
        if not force_refresh:
            cached = await cache_manager.get(key)
            if cached is not None:
                return cached

        # Compute and cache
        value = await compute_func()
        await cache_manager.set(key, value, ttl)
        return value

class CacheAnalytics:
    """Cache performance analytics"""

    def __init__(self):
        self.hits = 0
        self.misses = 0
        self.errors = 0

    def record_hit(self):
        self.hits += 1

    def record_miss(self):
        self.misses += 1

    def record_error(self):
        self.errors += 1

    def get_stats(self) -> Dict[str, Any]:
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0

        return {
            "hits": self.hits,
            "misses": self.misses,
            "errors": self.errors,
            "total_requests": total,
            "hit_rate_percent": round(hit_rate, 2)
        }

# Global instances
cdn_manager = CDNManager()
advanced_cache_manager = AdvancedCacheManager()
cache_analytics = CacheAnalytics()

# Common cache warming functions
async def warm_user_profiles():
    """Warm frequently accessed user profiles"""
    # This would query for top users and cache their profiles
    logger.info("Warming user profile cache...")

async def warm_trending_content():
    """Warm trending content cache"""
    # This would cache trending solutions, events, etc.
    logger.info("Warming trending content cache...")

async def warm_system_config():
    """Warm system configuration cache"""
    # This would cache feature flags, settings, etc.
    logger.info("Warming system config cache...")

# Setup default cache warmers
async def setup_default_cache_warmers():
    """Setup default cache warming functions"""
    await advanced_cache_manager.setup_cache_warmer("user_profiles", warm_user_profiles)
    await advanced_cache_manager.setup_cache_warmer("trending_content", warm_trending_content)
    await advanced_cache_manager.setup_cache_warmer("system_config", warm_system_config)

# Setup default invalidation rules
async def setup_default_invalidation_rules():
    """Setup default cache invalidation rules"""
    # When user profile changes, invalidate related caches
    await advanced_cache_manager.setup_invalidation_rule("user:*", ["user_profiles", "feed:*"])
    # When content changes, invalidate related caches
    await advanced_cache_manager.setup_invalidation_rule("solution:*", ["trending_content", "feed:*"])
    await advanced_cache_manager.setup_invalidation_rule("event:*", ["trending_content", "feed:*"])
    # When assets change, purge CDN
    await advanced_cache_manager.setup_invalidation_rule("asset:*", [])

# Cache key generation utilities
def generate_cache_key(prefix: str, *args, **kwargs) -> str:
    """
    Generate consistent cache keys

    Args:
        prefix: Cache key prefix
        *args: Positional arguments to include
        **kwargs: Keyword arguments to include

    Returns:
        Cache key string
    """
    key_parts = [prefix]
    key_parts.extend(str(arg) for arg in args)

    if kwargs:
        sorted_kwargs = sorted(kwargs.items())
        key_parts.extend(f"{k}:{v}" for k, v in sorted_kwargs)

    key_string = ":".join(key_parts)

    # If key is too long, hash it
    if len(key_string) > 250:
        key_string = hashlib.md5(key_string.encode()).hexdigest()

    return key_string

def generate_content_hash(content: Any) -> str:
    """
    Generate content hash for cache versioning

    Args:
        content: Content to hash

    Returns:
        MD5 hash string
    """
    if isinstance(content, (dict, list)):
        content_str = json.dumps(content, sort_keys=True, default=str)
    else:
        content_str = str(content)

    return hashlib.md5(content_str.encode()).hexdigest()[:8]