"""
API Response Caching Headers Middleware
Adds appropriate Cache-Control headers to API responses
"""
import time
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

class APICacheHeadersMiddleware(BaseHTTPMiddleware):
    """
    Adds Cache-Control headers to API responses based on endpoint patterns.
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)
        # Cache durations in seconds
        self.cache_durations = {
            # Public data that rarely changes
            "sectors": 3600,  # 1 hour
            "compliance/public": 1800,  # 30 minutes
            "health": 60,  # 1 minute

            # User-specific data (no cache)
            "me": 0,
            "my": 0,
            "profile": 0,
            "notifications": 0,
            "feed": 0,

            # Semi-static data
            "events": 300,  # 5 minutes
            "solutions": 300,  # 5 minutes
            "council-rooms": 300,  # 5 minutes
        }

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)

        # Only add cache headers to API responses
        if not request.url.path.startswith("/api/"):
            return response

        # Don't cache error responses
        if response.status_code >= 400:
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            return response

        # Don't cache authenticated requests (they may contain user data)
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer ") or request.cookies.get("gcn_token"):
            response.headers["Cache-Control"] = "private, no-cache"
            return response

        # Determine cache duration based on path
        path = request.url.path.replace("/api/", "")
        cache_duration = 0  # Default: no cache

        for pattern, duration in self.cache_durations.items():
            if pattern in path:
                cache_duration = duration
                break

        if cache_duration > 0:
            response.headers["Cache-Control"] = f"public, max-age={cache_duration}"
            response.headers["Expires"] = self._get_expires_header(cache_duration)
        else:
            response.headers["Cache-Control"] = "no-cache"

        return response

    def _get_expires_header(self, duration: int) -> str:
        """Generate Expires header"""
        import email.utils
        from datetime import datetime, timedelta
        expires_time = datetime.utcnow() + timedelta(seconds=duration)
        return email.utils.formatdate(time.mktime(expires_time.timetuple()), usegmt=True)