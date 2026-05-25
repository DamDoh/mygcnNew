"""
GCN Middleware Layer
Rate limiting, request tracking, and security middleware
"""
import time
import asyncio
import logging
from typing import Callable, Optional
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from datetime import datetime, timezone

from core.cache import cache_manager, CacheKeys

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using Redis.
    Limits requests per user/IP within a time window.
    """
    
    def __init__(
        self, 
        app, 
        max_requests: int = 100,
        window_seconds: int = 60,
        exclude_paths: list = None
    ):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.exclude_paths = exclude_paths or ["/health", "/metrics", "/docs", "/openapi.json"]
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for excluded paths
        if any(request.url.path.startswith(path) for path in self.exclude_paths):
            return await call_next(request)
        
        # Get identifier (user_id from auth or IP)
        identifier = self._get_identifier(request)
        endpoint = f"{request.method}:{request.url.path}"
        
        # Check rate limit
        key = CacheKeys.rate_limit(identifier, endpoint)
        is_allowed, remaining = await cache_manager.check_rate_limit(
            key, self.max_requests, self.window_seconds
        )
        
        if not is_allowed:
            logger.warning(f"Rate limit exceeded for {identifier} on {endpoint}")
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded",
                    "retry_after": self.window_seconds
                },
                headers={
                    "Retry-After": str(self.window_seconds),
                    "X-RateLimit-Limit": str(self.max_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + self.window_seconds)
                }
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + self.window_seconds)
        
        return response
    
    def _get_identifier(self, request: Request) -> str:
        """Get rate limit identifier from request"""
        # Try to get user_id from auth header
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            # Extract user from token (simplified - in production use proper JWT decode)
            return f"user:{auth_header[:50]}"
        
        # Fall back to IP address
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return f"ip:{forwarded.split(',')[0].strip()}"
        
        return f"ip:{request.client.host if request.client else 'unknown'}"


class RequestTrackingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for tracking request metrics.
    Records latency, status codes, and request counts.
    """
    
    def __init__(self, app, service_name: str = "gcn-api"):
        super().__init__(app)
        self.service_name = service_name
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # Generate request ID
        request_id = f"{int(start_time * 1000)}-{id(request)}"
        
        # Add request context
        request.state.request_id = request_id
        request.state.start_time = start_time
        
        try:
            response = await call_next(request)
            
            # Calculate latency
            latency = time.time() - start_time
            
            # Log request
            logger.info(
                f"[{request_id}] {request.method} {request.url.path} "
                f"-> {response.status_code} ({latency:.3f}s)"
            )
            
            # Add tracking headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{latency:.3f}s"
            
            # Track metrics in Redis
            if cache_manager.is_available:
                await self._track_metrics(request, response, latency)
            
            return response
            
        except Exception as e:
            latency = time.time() - start_time
            logger.error(
                f"[{request_id}] {request.method} {request.url.path} "
                f"-> ERROR ({latency:.3f}s): {str(e)}"
            )
            raise
    
    async def _track_metrics(self, request: Request, response: Response, latency: float):
        """Track request metrics in Redis"""
        try:
            now = datetime.now(timezone.utc)
            minute_key = now.strftime("%Y%m%d%H%M")
            
            # Increment request counter
            await cache_manager.increment(f"metrics:requests:{minute_key}")
            
            # Track by status code
            status_bucket = f"{response.status_code // 100}xx"
            await cache_manager.increment(f"metrics:status:{status_bucket}:{minute_key}")
            
            # Track by endpoint
            endpoint = f"{request.method}:{request.url.path}"
            await cache_manager.increment(f"metrics:endpoint:{endpoint}:{minute_key}")
            
            # Set expiry (keep 1 hour of metrics)
            for key in [
                f"metrics:requests:{minute_key}",
                f"metrics:status:{status_bucket}:{minute_key}",
                f"metrics:endpoint:{endpoint}:{minute_key}"
            ]:
                await cache_manager._client.expire(key, 3600)
                
        except Exception as e:
            logger.error(f"Failed to track metrics: {e}")


class IpBanMiddleware(BaseHTTPMiddleware):
    """
    Checks if the requesting IP is banned. Returns 403 if so.
    Runs before all other auth/rate-limit middleware.
    """

    # Paths that bypass ban check (health, static)
    BYPASS_PATHS = {"/health", "/metrics", "/api/docs", "/api/openapi.json"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in self.BYPASS_PATHS:
            return await call_next(request)

        forwarded = request.headers.get("X-Forwarded-For")
        ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")

        try:
            from core.ip_ban import is_ip_banned
            if await is_ip_banned(ip):
                logger.warning(f"Blocked request from banned IP {ip}")
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Access denied. Your IP has been temporarily blocked due to suspicious activity."},
                )
        except Exception:
            pass  # Fail open on error

        return await call_next(request)


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to limit request body size.
    Prevents DoS attacks via excessively large payloads.
    """
    
    def __init__(self, app: ASGIApp, max_size: int = 10 * 1024 * 1024):
        super().__init__(app)
        self.max_size = max_size  # 10MB default
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Check content length header if present
        content_length = request.headers.get('content-length')
        if content_length:
            try:
                size = int(content_length)
                if size > self.max_size:
                    logger.warning(f"Request too large: {size} bytes (max: {self.max_size})")
                    return JSONResponse(
                        status_code=413,
                        content={"detail": f"Request body too large. Maximum size is {self.max_size // (1024*1024)}MB"}
                    )
            except (ValueError, TypeError):
                pass  # Invalid content-length, let downstream handle
        
        # For chunked requests, we can't check upfront - rely on server limits
        response = await call_next(request)
        return response


class AuthRateLimitMiddleware(BaseHTTPMiddleware):
    """
    Stricter rate limiting for authentication endpoints.
    Limits to 5 attempts per minute per IP on login/register/password-reset.
    """

    AUTH_PATHS = {
        "/api/auth/login",
        "/api/auth/register",
        "/api/auth/phone/login",
        "/api/auth/phone/register",
        "/api/auth/forgot-password",
        "/api/auth/reset-password",
        "/api/auth/phone/verify",
        "/api/auth/passkey/login/finish",
        "/api/auth/passkey/register/finish",
    }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.method == "POST" and request.url.path in self.AUTH_PATHS:
            forwarded = request.headers.get("X-Forwarded-For")
            ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
            key = CacheKeys.rate_limit(f"auth:{ip}", request.url.path)
            is_allowed, remaining = await cache_manager.check_rate_limit(key, 5, 60)
            if not is_allowed:
                logger.warning(f"Auth rate limit exceeded for IP {ip} on {request.url.path}")
                # Log to security_events for dashboard
                try:
                    from core.database import db
                    await db.security_events.insert_one({
                        "event_type": "auth_rate_limited",
                        "ip_address": ip,
                        "endpoint": request.url.path,
                        "user_agent": request.headers.get("User-Agent", ""),
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    })
                    # Trigger alert check in background
                    import asyncio as _asyncio
                    from core.security_alerts import check_and_alert
                    _asyncio.create_task(check_and_alert("auth_rate_limited", ip))
                except Exception:
                    pass
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many attempts. Please try again later."},
                    headers={"Retry-After": "60"},
                )
        
        response = await call_next(request)
        
        # Log failed login attempts (401 on auth endpoints)
        if request.method == "POST" and request.url.path in self.AUTH_PATHS and response.status_code == 401:
            forwarded = request.headers.get("X-Forwarded-For")
            ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
            try:
                from core.database import db
                await db.security_events.insert_one({
                    "event_type": "failed_login",
                    "ip_address": ip,
                    "endpoint": request.url.path,
                    "user_agent": request.headers.get("User-Agent", ""),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                })
                # Trigger alert check in background
                from core.security_alerts import check_and_alert
                asyncio.create_task(check_and_alert("failed_login", ip))
            except Exception:
                pass
        
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware for adding security headers including HSTS and CSP.
    Uses nonce-based CSP in production to avoid 'unsafe-inline'.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        # HSTS - enforce HTTPS for 1 year including subdomains
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
        
        # Content Security Policy with nonce support
        # Generate a random nonce for this response
        import secrets
        import base64
        nonce = base64.urlsafe_b64encode(secrets.token_bytes(16)).decode('ascii')
        
        # Store nonce in response header for frontend to use
        response.headers["X-Content-Security-Policy-Nonce"] = nonce
        
        # Determine environment
        import os
        environment = os.environ.get('ENVIRONMENT', 'development')
        
        if environment == 'production':
            # Production: Strict CSP with nonce, no unsafe-inline/unsafe-eval
            csp_parts = [
                "default-src 'self'",
                f"script-src 'self' 'nonce-{nonce}' https://accounts.google.com https://connect.facebook.net",
                "style-src 'self' https://fonts.googleapis.com",
                "font-src 'self' https://fonts.gstatic.com data:",
                "img-src 'self' data: blob: https: http:",
                "connect-src 'self' https: wss:",
                "frame-src https://accounts.google.com https://www.facebook.com https://js.stripe.com",
                "object-src 'none'",
                "base-uri 'self'"
            ]
        else:
            # Development: Allow unsafe for convenience
            csp_parts = [
                "default-src 'self'",
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://accounts.google.com https://connect.facebook.net",
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
                "font-src 'self' https://fonts.gstatic.com data:",
                "img-src 'self' data: blob: https: http:",
                "connect-src 'self' https: wss:",
                "frame-src https://accounts.google.com https://www.facebook.com https://js.stripe.com",
                "object-src 'none'",
                "base-uri 'self'"
            ]
        
        response.headers["Content-Security-Policy"] = "; ".join(csp_parts)
        
        return response


class CompressionMiddleware(BaseHTTPMiddleware):
    """
    Middleware for response compression tracking.
    Actual compression is handled by reverse proxy (nginx).
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Indicate compression support
        response.headers["Vary"] = "Accept-Encoding"
        
        return response


class GeoBlockingMiddleware(BaseHTTPMiddleware):
    """
    Geo-blocking middleware that checks IP against configured rules.
    Returns 403 if IP is blocked by country/region/CIDR rules.
    """
    
    # Paths that bypass geo-blocking (health, static, admin panel itself)
    BYPASS_PATHS = {"/health", "/metrics", "/api/docs", "/api/openapi.json", "/api/admin/geo-blocking"}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip for bypass paths
        if any(request.url.path.startswith(path) for path in self.BYPASS_PATHS):
            return await call_next(request)
        
        # Get client IP
        forwarded = request.headers.get("X-Forwarded-For")
        ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
        
        try:
            from core.geo_blocking import check_access, get_geo_settings
            
            # Check if geo-blocking is enabled
            settings = await get_geo_settings()
            if not settings.get("enabled"):
                return await call_next(request)
            
            # Check access
            is_allowed, reason, rule = await check_access(ip)
            
            if not is_allowed:
                logger.warning(f"Blocked request from {ip} due to geo-blocking: {reason}")
                return JSONResponse(
                    status_code=403,
                    content={
                        "detail": "Access denied from your region. Your geographic location does not have permission to access this resource.",
                        "geo_blocked": True,
                        "reason": reason,
                    },
                )
        except Exception as e:
            # Fail open on error - don't block legitimate users due to system error
            logger.error(f"Geo-blocking check failed: {e}")
        
        return await call_next(request)


class GlobalExceptionMiddleware(BaseHTTPMiddleware):
    """Catch unhandled exceptions and return proper JSON error responses"""
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await call_next(request)
        except Exception as e:
            logger.error(f"Unhandled exception: {e}", exc_info=True)
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"}
            )
