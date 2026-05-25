"""
GCN CSRF Protection Middleware
Validates CSRF tokens on state-changing requests when Redis is available.
Gracefully passes through when Redis is unavailable.
Uses JSONResponse instead of HTTPException (BaseHTTPMiddleware compatibility).
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from starlette.requests import Request
from starlette.responses import JSONResponse

from core.cache import cache_manager
from core.auth import validate_csrf_token
import jwt
from core.config import settings
import logging

logger = logging.getLogger(__name__)


class CSRFMiddleware(BaseHTTPMiddleware):
    """
    CSRF protection middleware.
    When Redis (cache) is unavailable, gracefully skips CSRF enforcement.
    JWT auth validation is already handled by route-level dependencies.
    """
    
    # Paths exempt from CSRF validation
    EXEMPT_PATHS = [
        "/api/auth/login",
        "/api/auth/register",
        "/api/auth/refresh",
        "/api/auth/forgot-password",
        "/api/auth/reset-password",
        "/api/auth/verify-email",
        "/api/auth/phone/login",
        "/api/auth/phone/register",
        "/api/auth/passkey",
        "/api/health",
        "/api/webhooks/stripe",
        "/api/webhooks/resend",
    ]
    
    SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        # Skip for safe methods
        if request.method in self.SAFE_METHODS:
            return await call_next(request)
        
        # Skip exempt paths
        path = request.url.path
        if any(path.startswith(exempt) for exempt in self.EXEMPT_PATHS):
            return await call_next(request)
        
        # If Redis/cache is not available, skip CSRF validation entirely.
        # JWT auth is still enforced at the route handler level.
        if not cache_manager.is_available:
            return await call_next(request)
        
        # CSRF enforcement only when Redis IS available
        try:
            csrf_token = request.headers.get("X-CSRF-Token")
            if not csrf_token:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "CSRF token required. Include X-CSRF-Token header."}
                )
            
            # Extract user from JWT (cookie or Authorization header)
            token = request.cookies.get("gcn_token")
            if not token:
                auth_header = request.headers.get("Authorization", "")
                if auth_header.startswith("Bearer "):
                    token = auth_header[7:]
            
            if not token:
                # Let route-level auth handle this
                return await call_next(request)
            
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            user_id = payload.get("user_id")
            
            csrf_key = f"csrf:{user_id}"
            stored_hash = await cache_manager.get(csrf_key)
            
            if stored_hash and not validate_csrf_token(csrf_token, stored_hash):
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Invalid CSRF token"}
                )
        except jwt.PyJWTError:
            # Let route-level auth handle invalid JWTs
            pass
        except Exception as e:
            # Fail open — don't block requests due to CSRF check errors
            logger.warning(f"CSRF check error (failing open): {e}")
        
        return await call_next(request)
