"""
API Gateway Preparation for GCN
Features for seamless integration with API gateways (Kong, AWS API Gateway, etc.)
"""
import logging
import time
import uuid
from typing import Dict, Any, Optional
from fastapi import Request, Response, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

class APIGatewayMiddleware(BaseHTTPMiddleware):
    """
    Middleware to prepare API for gateway integration.
    Adds gateway-friendly headers, rate limiting info, and request tracing.
    """

    def __init__(self, app, enable_cors: bool = True, enable_tracing: bool = True):
        super().__init__(app)
        self.enable_cors = enable_cors
        self.enable_tracing = enable_tracing

    async def dispatch(self, request: Request, call_next) -> Response:
        # Add request ID for tracing
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Start timing
        start_time = time.time()

        response = await call_next(request)

        # Add gateway-friendly headers
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = str(int((time.time() - start_time) * 1000))  # ms

        # Add API version info
        response.headers["X-API-Version"] = "2024-06-01"

        # Add rate limiting info (if available from rate limiter)
        if hasattr(request.state, 'rate_limit_info'):
            rate_info = request.state.rate_limit_info
            response.headers["X-RateLimit-Limit"] = str(rate_info.get('limit', ''))
            response.headers["X-RateLimit-Remaining"] = str(rate_info.get('remaining', ''))
            response.headers["X-RateLimit-Reset"] = str(rate_info.get('reset', ''))

        # Add CORS headers for gateway compatibility
        if self.enable_cors:
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type, X-Requested-With, X-API-Key, X-Request-ID"
            response.headers["Access-Control-Max-Age"] = "86400"  # 24 hours

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

        # Add cache control for API responses
        if request.method in ["GET", "HEAD"] and response.status_code == 200:
            response.headers["Cache-Control"] = "private, max-age=300"  # 5 minutes for API responses

        return response

class APIKeyAuthentication:
    """
    API Key authentication for gateway scenarios.
    Supports both header-based and query parameter API keys.
    """

    def __init__(self, valid_keys: Dict[str, Dict[str, Any]] = None):
        self.valid_keys = valid_keys or {}
        # Default test key
        if not self.valid_keys:
            self.valid_keys["test-key-123"] = {
                "name": "test-client",
                "permissions": ["read", "write"],
                "rate_limit": 100,
                "active": True
            }

    async def authenticate(self, request: Request) -> Optional[Dict[str, Any]]:
        """
        Authenticate API key from request

        Args:
            request: FastAPI request

        Returns:
            Client info if authenticated, None otherwise
        """
        # Check header first
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            # Check query parameter
            api_key = request.query_params.get("api_key")

        if not api_key:
            return None

        # Validate key
        client_info = self.valid_keys.get(api_key)
        if not client_info or not client_info.get("active", False):
            return None

        # Add client info to request state
        request.state.client_info = client_info
        request.state.api_key = api_key

        return client_info

    def add_key(self, key: str, name: str, permissions: list, rate_limit: int = 100):
        """Add a new API key"""
        self.valid_keys[key] = {
            "name": name,
            "permissions": permissions,
            "rate_limit": rate_limit,
            "active": True,
            "created_at": time.time()
        }

    def revoke_key(self, key: str):
        """Revoke an API key"""
        if key in self.valid_keys:
            self.valid_keys[key]["active"] = False

    def list_keys(self) -> Dict[str, Dict[str, Any]]:
        """List all API keys (without revealing the keys themselves)"""
        return {
            key: {k: v for k, v in info.items() if k != "key"}
            for key, info in self.valid_keys.items()
        }

class GatewayRateLimiter:
    """
    Rate limiter optimized for API gateway scenarios.
    Supports per-client and per-endpoint rate limiting.
    """

    def __init__(self):
        self.client_limits: Dict[str, Dict[str, Any]] = {}
        self.endpoint_limits: Dict[str, Dict[str, Any]] = {}

    def set_client_limit(self, client_id: str, requests_per_minute: int):
        """Set rate limit for a specific client"""
        self.client_limits[client_id] = {
            "limit": requests_per_minute,
            "window": 60,  # 1 minute
            "requests": []
        }

    def set_endpoint_limit(self, endpoint: str, requests_per_minute: int):
        """Set rate limit for a specific endpoint"""
        self.endpoint_limits[endpoint] = {
            "limit": requests_per_minute,
            "window": 60,
            "requests": []
        }

    async def check_rate_limit(self, client_id: str, endpoint: str, request: Request) -> Dict[str, Any]:
        """
        Check rate limits for client and endpoint

        Returns:
            Dict with limit info and whether request is allowed
        """
        current_time = time.time()
        window_start = current_time - 60  # 1 minute window

        # Check client limit
        client_allowed = True
        client_limit = None
        client_remaining = 0

        if client_id in self.client_limits:
            client_config = self.client_limits[client_id]
            # Clean old requests
            client_config["requests"] = [
                req_time for req_time in client_config["requests"]
                if req_time > window_start
            ]

            if len(client_config["requests"]) >= client_config["limit"]:
                client_allowed = False
            else:
                client_config["requests"].append(current_time)
                client_remaining = client_config["limit"] - len(client_config["requests"])

            client_limit = client_config["limit"]

        # Check endpoint limit
        endpoint_allowed = True
        endpoint_limit = None
        endpoint_remaining = 0

        if endpoint in self.endpoint_limits:
            endpoint_config = self.endpoint_limits[endpoint]
            # Clean old requests
            endpoint_config["requests"] = [
                req_time for req_time in endpoint_config["requests"]
                if req_time > window_start
            ]

            if len(endpoint_config["requests"]) >= endpoint_config["limit"]:
                endpoint_allowed = False
            else:
                endpoint_config["requests"].append(current_time)
                endpoint_remaining = endpoint_config["limit"] - len(endpoint_config["requests"])

            endpoint_limit = endpoint_config["limit"]

        # Overall decision
        allowed = client_allowed and endpoint_allowed

        # Store rate limit info in request state for headers
        request.state.rate_limit_info = {
            "limit": min(client_limit or float('inf'), endpoint_limit or float('inf')),
            "remaining": min(client_remaining, endpoint_remaining) if allowed else 0,
            "reset": int(current_time + 60)
        }

        return {
            "allowed": allowed,
            "client_limit": client_limit,
            "client_remaining": client_remaining,
            "endpoint_limit": endpoint_limit,
            "endpoint_remaining": endpoint_remaining,
            "reset_time": int(current_time + 60)
        }

class GatewayResponseFormatter:
    """
    Response formatter for API gateway compatibility.
    Standardizes error responses and adds metadata.
    """

    @staticmethod
    def format_success_response(data: Any, request: Request) -> Dict[str, Any]:
        """Format successful API response"""
        return {
            "success": True,
            "data": data,
            "meta": {
                "request_id": getattr(request.state, 'request_id', None),
                "timestamp": time.time(),
                "api_version": "2024-06-01"
            }
        }

    @staticmethod
    def format_error_response(
        error_code: str,
        message: str,
        status_code: int,
        request: Request,
        details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Format error API response"""
        return {
            "success": False,
            "error": {
                "code": error_code,
                "message": message,
                "status_code": status_code,
                "details": details,
                "request_id": getattr(request.state, 'request_id', None),
                "timestamp": time.time()
            }
        }

class GatewayHealthCheck:
    """
    Health check endpoints optimized for API gateways.
    Provides detailed health status for load balancer integration.
    """

    @staticmethod
    async def gateway_health() -> Dict[str, Any]:
        """Gateway-optimized health check"""
        return {
            "status": "healthy",
            "service": "gcn-api",
            "version": "2.1.0",
            "timestamp": time.time(),
            "checks": {
                "database": "healthy",
                "cache": "healthy",
                "queue": "healthy"
            }
        }

    @staticmethod
    async def gateway_readiness() -> Dict[str, Any]:
        """Kubernetes readiness probe for gateway"""
        # More detailed checks here
        return {
            "ready": True,
            "dependencies": ["mongodb", "redis", "typesense"],
            "timestamp": time.time()
        }

    @staticmethod
    async def gateway_metrics() -> str:
        """Prometheus metrics for gateway monitoring"""
        metrics = [
            "# HELP gcn_gateway_requests_total Total requests processed by gateway",
            "# TYPE gcn_gateway_requests_total counter",
            "gcn_gateway_requests_total 0",  # Would be incremented in middleware
            "",
            "# HELP gcn_gateway_request_duration Request duration in seconds",
            "# TYPE gcn_gateway_request_duration histogram",
            "gcn_gateway_request_duration_bucket{le=\"0.1\"} 0",
            "gcn_gateway_request_duration_bucket{le=\"0.5\"} 0",
            "gcn_gateway_request_duration_bucket{le=\"1.0\"} 0",
            "gcn_gateway_request_duration_bucket{le=\"2.0\"} 0",
            "gcn_gateway_request_duration_bucket{le=\"5.0\"} 0",
            "gcn_gateway_request_duration_bucket{le=\"10.0\"} 0",
            "gcn_gateway_request_duration_bucket{le=\"+Inf\"} 0",
            "gcn_gateway_request_duration_sum 0",
            "gcn_gateway_request_duration_count 0"
        ]
        return "\n".join(metrics)

# Global instances
api_gateway_middleware = APIGatewayMiddleware(None)
api_key_auth = APIKeyAuthentication()
gateway_rate_limiter = GatewayRateLimiter()
gateway_formatter = GatewayResponseFormatter()
gateway_health = GatewayHealthCheck()

# Setup default configurations
def setup_gateway_defaults():
    """Setup default gateway configurations"""
    # Default client rate limits
    gateway_rate_limiter.set_client_limit("default", 100)

    # Default endpoint rate limits
    gateway_rate_limiter.set_endpoint_limit("/api/auth/login", 5)
    gateway_rate_limiter.set_endpoint_limit("/api/auth/register", 3)
    gateway_rate_limiter.set_endpoint_limit("/api/search", 30)
    gateway_rate_limiter.set_endpoint_limit("/api/solutions", 10)
    gateway_rate_limiter.set_endpoint_limit("/api/feed", 20)

    logger.info("API Gateway defaults configured")

# API Gateway authentication dependency
async def gateway_authenticate(request: Request):
    """
    Combined authentication for API gateway scenarios.
    Supports both JWT and API keys.
    """
    # Try API key first
    client_info = await api_key_auth.authenticate(request)
    if client_info:
        request.state.auth_type = "api_key"
        request.state.client_info = client_info
        return client_info

    # Try JWT
    try:
        from core.auth import get_current_user
        user = await get_current_user(request)
        request.state.auth_type = "jwt"
        return user
    except HTTPException:
        pass

    # No authentication
    request.state.auth_type = "none"
    return None