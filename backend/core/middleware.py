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
from core.performance_monitor import performance_monitor

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Advanced rate limiting middleware with endpoint-specific limits.
    Uses Redis for distributed rate limiting.
    """

    # Endpoint-specific rate limits (requests per minute)
    ENDPOINT_LIMITS = {
        # Authentication endpoints (stricter limits)
        "/api/auth/login": (5, 60),  # 5 per minute
        "/api/auth/register": (3, 60),  # 3 per minute
        "/api/auth/forgot-password": (3, 60),  # 3 per minute
        "/api/auth/reset-password": (3, 60),  # 3 per minute

        # Search endpoints
        "/api/search": (30, 60),  # 30 per minute

        # Content creation
        "/api/solutions": (10, 60),  # 10 per minute
        "/api/feed": (20, 60),  # 20 per minute
        "/api/events": (5, 60),  # 5 per minute

        # File uploads
        "/api/storage": (10, 60),  # 10 per minute

        # AI endpoints
        "/api/council-rooms/ai": (20, 60),  # 20 per minute

        # Admin endpoints
        "/api/admin": (60, 60),  # 60 per minute for admins
    }

    def __init__(
        self,
        app,
        max_requests: int = 100,
        window_seconds: int = 60,
        exclude_paths: list = None
    ):
        super().__init__(app)
        self.default_max_requests = max_requests
        self.default_window_seconds = window_seconds
        self.exclude_paths = exclude_paths or ["/health", "/metrics", "/docs", "/openapi.json"]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for excluded paths
        if any(request.url.path.startswith(path) for path in self.exclude_paths):
            return await call_next(request)

        # Get rate limit for this endpoint
        max_requests, window_seconds = self._get_endpoint_limits(request)

        # Get identifier (user_id from auth or IP)
        identifier = self._get_identifier(request)
        endpoint = f"{request.method}:{request.url.path}"

        # Check rate limit
        key = CacheKeys.rate_limit(identifier, endpoint)
        is_allowed, remaining = await cache_manager.check_rate_limit(
            key, max_requests, window_seconds
        )

        if not is_allowed:
            logger.warning(f"Rate limit exceeded for {identifier} on {endpoint} ({max_requests}/{window_seconds}s)")
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded",
                    "retry_after": window_seconds
                },
                headers={
                    "Retry-After": str(window_seconds),
                    "X-RateLimit-Limit": str(max_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + window_seconds)
                }
            )

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + window_seconds)

        return response

    def _get_endpoint_limits(self, request: Request) -> tuple:
        """Get rate limit for specific endpoint"""
        path = request.url.path

        # Check for exact matches first
        for endpoint_path, limits in self.ENDPOINT_LIMITS.items():
            if path.startswith(endpoint_path):
                return limits

        # Return default limits
        return (self.default_max_requests, self.default_window_seconds)
    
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
        """Track request metrics using performance monitor"""
        try:
            # Extract user ID from request state if available
            user_id = getattr(request.state, 'user_id', None)

            # Track using performance monitor
            await performance_monitor.track_request(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=latency * 1000,  # Convert to milliseconds
                user_id=user_id
            )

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
    Complete OWASP security headers middleware.
    Implements all recommended security headers for production.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        # Determine environment
        import os
        environment = os.environ.get('ENVIRONMENT', 'development')

        # OWASP Recommended Security Headers

        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # XSS protection (legacy, CSP is better)
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Referrer policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Feature policy / permissions policy
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=(), "
            "payment=(), usb=(), magnetometer=(), "
            "accelerometer=(), gyroscope=(), speaker=(), "
            "fullscreen=(self), autoplay=()"
        )

        # DNS prefetch control
        response.headers["X-DNS-Prefetch-Control"] = "off"

        # HSTS - only in production with HTTPS
        if environment == 'production':
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"

        # Cross-Origin policies
        response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "cross-origin"

        # Remove server header (don't leak server info)
        if "Server" in response.headers:
            del response.headers["Server"]
        if "X-Powered-By" in response.headers:
            del response.headers["X-Powered-By"]

        # Generate CSP nonce
        import secrets
        import base64
        nonce = base64.urlsafe_b64encode(secrets.token_bytes(16)).decode('ascii')
        response.headers["X-Content-Security-Policy-Nonce"] = nonce

        # Content Security Policy
        if environment == 'production':
            # Strict CSP for production
            csp_parts = [
                "default-src 'self'",
                f"script-src 'self' 'nonce-{nonce}' https://us.i.posthog.com https://*.posthog.com",
                "style-src 'self' https://fonts.googleapis.com 'unsafe-inline'",  # Allow inline styles for some components
                "font-src 'self' https://fonts.gstatic.com data:",
                "img-src 'self' data: blob: https: http:",
                "connect-src 'self' https: wss:",
                "frame-src https://accounts.google.com https://www.facebook.com https://js.stripe.com",
                "object-src 'none'",
                "base-uri 'self'",
                "form-action 'self'",
                "frame-ancestors 'none'",  # Deny embedding
                "upgrade-insecure-requests"  # Force HTTPS
            ]
        else:
            # Development CSP (more permissive)
            csp_parts = [
                "default-src 'self'",
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://accounts.google.com https://connect.facebook.net",
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
                "font-src 'self' https://fonts.gstatic.com data:",
                "img-src 'self' data: blob: https: http:",
                "connect-src 'self' https: wss: http:",  # Allow HTTP in dev
                "frame-src https://accounts.google.com https://www.facebook.com https://js.stripe.com",
                "object-src 'none'",
                "base-uri 'self'",
                "form-action 'self'"
            ]

        response.headers["Content-Security-Policy"] = "; ".join(csp_parts)

        return response


class CompressionMiddleware(BaseHTTPMiddleware):
    """
    Middleware for response compression.
    Compresses API responses to reduce bandwidth usage.
    """

    def __init__(self, app: ASGIApp, minimum_size: int = 1024):
        super().__init__(app)
        self.minimum_size = minimum_size  # Only compress responses larger than this

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        # Indicate compression support
        response.headers["Vary"] = "Accept-Encoding"

        # Check if response should be compressed
        if self._should_compress(request, response):
            response = self._compress_response(response)

        return response

    def _should_compress(self, request: Request, response: Response) -> bool:
        """Determine if response should be compressed"""
        # Only compress successful responses
        if response.status_code >= 400:
            return False

        # Check Accept-Encoding header
        accept_encoding = request.headers.get("Accept-Encoding", "")
        if "gzip" not in accept_encoding and "deflate" not in accept_encoding:
            return False

        # Check content type (only compress JSON, HTML, CSS, JS)
        content_type = response.headers.get("Content-Type", "")
        compressible_types = [
            "application/json",
            "text/html",
            "text/css",
            "application/javascript",
            "text/javascript",
            "text/plain"
        ]

        if not any(ct in content_type for ct in compressible_types):
            return False

        # Check content length
        content_length = response.headers.get("Content-Length")
        if content_length:
            try:
                size = int(content_length)
                return size >= self.minimum_size
            except ValueError:
                pass

        return True

    def _compress_response(self, response: Response) -> Response:
        """Compress the response using gzip"""
        import gzip
        import io

        # Get response content
        if hasattr(response, 'body'):
            content = response.body
        else:
            # For streaming responses, we can't compress
            response.headers["Content-Encoding"] = "identity"
            return response

        # Compress content
        buffer = io.BytesIO()
        with gzip.GzipFile(fileobj=buffer, mode='wb') as f:
            f.write(content)

        compressed_content = buffer.getvalue()

        # Update response
        response.body = compressed_content
        response.headers["Content-Encoding"] = "gzip"
        response.headers["Content-Length"] = str(len(compressed_content))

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
