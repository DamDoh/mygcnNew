"""
Per-User Concurrent Request Limiter
Prevents any single user from overwhelming the AI subsystem.
"""
import asyncio
import time
from collections import defaultdict
from typing import Dict, List


class PerUserRateLimiter:
    """
    Tracks concurrent active requests per user.
    Rejects new requests if user exceeds the concurrent limit.
    """

    def __init__(self, max_concurrent: int = 3):
        self.max_concurrent = max_concurrent
        self._active_requests: Dict[str, List[float]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def acquire(self, user_id: str) -> bool:
        """
        Check if user can make a new request.
        Returns True if allowed, False if rate limited.
        """
        async with self._lock:
            now = time.time()
            self._cleanup(user_id, now)

            active_count = len(self._active_requests[user_id])
            if active_count >= self.max_concurrent:
                return False

            self._active_requests[user_id].append(now)
            return True

    async def release(self, user_id: str):
        """Release a completed request slot for the user."""
        async with self._lock:
            self._cleanup(user_id, time.time())

    def _cleanup(self, user_id: str, now: float):
        """Remove requests older than 120 seconds (safety valve)."""
        if user_id in self._active_requests:
            self._active_requests[user_id] = [
                t for t in self._active_requests[user_id]
                if now - t < 120
            ]
            if not self._active_requests[user_id]:
                del self._active_requests[user_id]

    def get_active_count(self, user_id: str) -> int:
        """Get current active request count for user (thread-safe read)."""
        return len(self._active_requests.get(user_id, []))


# Global instance
request_limiter = PerUserRateLimiter(max_concurrent=3)