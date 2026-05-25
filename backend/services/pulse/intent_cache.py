"""
Intent Cache Module
Caches intent detection results to eliminate redundant LLM calls.
"""
import asyncio
import hashlib
from typing import Optional, Dict
from datetime import datetime

from core.cache import cache_manager


def _intent_hash(message: str, user_id: str) -> str:
    """Generate deterministic cache key for an intent query."""
    raw = f"{user_id}:{message.strip().lower()}"
    return f"pulse:intent:{hashlib.sha256(raw.encode()).hexdigest()[:16]}"


async def get_cached_intent(message: str, user_id: str) -> Optional[Dict]:
    """Check if intent is cached. Returns None if not found."""
    cache_key = _intent_hash(message, user_id)
    try:
        cached = await cache_manager.get(cache_key)
        if cached and isinstance(cached, dict):
            # Validate TTL — intent cache is short-lived (10 minutes)
            cached_at = cached.get("_cached_at")
            if cached_at:
                from datetime import datetime, timezone
                dt = datetime.fromisoformat(cached_at)
                if (datetime.now(timezone.utc) - dt).total_seconds() > 600:
                    await cache_manager.delete(cache_key)
                    return None
            return cached.get("intent")
    except Exception:
        pass
    return None


async def cache_intent(message: str, user_id: str, intent: Dict):
    """Store intent result in cache with 10-minute TTL."""
    cache_key = _intent_hash(message, user_id)
    try:
        await cache_manager.set(
            cache_key,
            {"intent": intent, "_cached_at": datetime.utcnow().isoformat()},
            ttl=600,
        )
    except Exception:
        pass