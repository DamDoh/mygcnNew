"""
API Versioning Strategy for GCN
Provides backward-compatible API versioning with deprecation support
"""
import logging
from typing import Dict, Any, Optional, Callable
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import re

logger = logging.getLogger(__name__)

# API Version Configuration
API_VERSIONS = {
    "2024-01-01": {
        "version": "2024-01-01",
        "status": "current",
        "deprecation_date": None,
        "sunset_date": None,
        "changelog": ["Initial API version"]
    },
    "2024-06-01": {
        "version": "2024-06-01",
        "status": "current",
        "deprecation_date": None,
        "sunset_date": None,
        "changelog": ["Enhanced security", "New endpoints"]
    }
}

DEFAULT_VERSION = "2024-06-01"
SUPPORTED_VERSIONS = list(API_VERSIONS.keys())

class APIVersioningMiddleware(BaseHTTPMiddleware):
    """
    API Versioning middleware that supports:
    - Accept header versioning: Accept: application/vnd.gcn.v1+json
    - URL path versioning: /api/v1/resource
    - Query parameter versioning: ?api_version=v1
    - Custom header: X-API-Version: v1
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # Extract API version from request
        version = self._extract_version(request)

        # Validate version
        if version and version not in SUPPORTED_VERSIONS:
            return self._create_version_error_response(version)

        # Check if version is deprecated
        if version and API_VERSIONS.get(version, {}).get("status") == "deprecated":
            # Add deprecation warning header
            response = await call_next(request)
            response.headers["X-API-Warning"] = f"API version {version} is deprecated. Please upgrade to {DEFAULT_VERSION}."
            response.headers["X-API-Deprecation-Date"] = API_VERSIONS[version].get("deprecation_date", "")
            response.headers["X-API-Sunset-Date"] = API_VERSIONS[version].get("sunset_date", "")
            return response

        # Add version info to request state
        request.state.api_version = version or DEFAULT_VERSION

        # Process request
        response = await call_next(request)

        # Add version headers to response
        response.headers["X-API-Version"] = request.state.api_version
        response.headers["X-API-Supported-Versions"] = ", ".join(SUPPORTED_VERSIONS)

        return response

    def _extract_version(self, request: Request) -> Optional[str]:
        """Extract API version from various sources"""

        # 1. Custom header: X-API-Version
        version = request.headers.get("X-API-Version")
        if version:
            return self._normalize_version(version)

        # 2. Accept header: application/vnd.gcn.v1+json
        accept = request.headers.get("Accept", "")
        match = re.search(r'application/vnd\.gcn\.([^+]+)\+json', accept)
        if match:
            return self._normalize_version(match.group(1))

        # 3. URL path: /api/v1/resource
        path_match = re.match(r'/api/v([0-9]{4}-[0-9]{2}-[0-9]{2})(/.*)?', str(request.url.path))
        if path_match:
            return path_match.group(1)

        # 4. Query parameter: ?api_version=v1
        query_version = request.query_params.get("api_version")
        if query_version:
            return self._normalize_version(query_version)

        # Default version
        return DEFAULT_VERSION

    def _normalize_version(self, version: str) -> str:
        """Normalize version string to canonical format"""
        version = version.strip().lower()

        # Handle common aliases
        aliases = {
            "v1": "2024-01-01",
            "v2": "2024-06-01",
            "latest": DEFAULT_VERSION,
            "current": DEFAULT_VERSION
        }

        if version in aliases:
            return aliases[version]

        # Return as-is if it's already in date format
        if re.match(r'^\d{4}-\d{2}-\d{2}$', version):
            return version

        return DEFAULT_VERSION

    def _create_version_error_response(self, requested_version: str) -> Response:
        """Create error response for unsupported API version"""
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=400,
            content={
                "error": {
                    "code": "UNSUPPORTED_API_VERSION",
                    "message": f"API version '{requested_version}' is not supported",
                    "supported_versions": SUPPORTED_VERSIONS,
                    "default_version": DEFAULT_VERSION
                }
            },
            headers={
                "X-API-Supported-Versions": ", ".join(SUPPORTED_VERSIONS),
                "X-API-Default-Version": DEFAULT_VERSION
            }
        )

def get_api_version(request: Request) -> str:
    """Get the API version for the current request"""
    return getattr(request.state, 'api_version', DEFAULT_VERSION)

def versioned_route(
    path: str,
    version: str = DEFAULT_VERSION,
    deprecated: bool = False,
    deprecated_in: Optional[str] = None,
    sunset_date: Optional[str] = None
):
    """
    Decorator for versioned API routes.

    Usage:
    @app.get("/users", response_model=UserResponse)
    @versioned_route("/users", version="2024-06-01")
    async def get_users():
        pass
    """
    def decorator(func: Callable) -> Callable:
        # Store version metadata on the function
        func._api_version = version
        func._deprecated = deprecated
        func._deprecated_in = deprecated_in
        func._sunset_date = sunset_date
        return func
    return decorator

def create_versioned_router(version: str, prefix: str = "/api"):
    """
    Create a versioned router for a specific API version.

    Usage:
    v1_router = create_versioned_router("2024-01-01")
    v1_router.include_router(users_router)
    """
    from fastapi import APIRouter

    # Create router with version-specific prefix
    if version == DEFAULT_VERSION:
        router = APIRouter(prefix=prefix)
    else:
        router = APIRouter(prefix=f"{prefix}/v{version.replace('-', '')}")

    return router

# Version compatibility helpers
def is_version_supported(version: str) -> bool:
    """Check if API version is supported"""
    return version in SUPPORTED_VERSIONS

def get_version_info(version: str) -> Dict[str, Any]:
    """Get information about a specific API version"""
    return API_VERSIONS.get(version, {})

def list_supported_versions() -> Dict[str, Dict[str, Any]]:
    """Get all supported API versions with their info"""
    return API_VERSIONS.copy()

def deprecate_version(version: str, deprecation_date: str, sunset_date: str):
    """Mark an API version as deprecated"""
    if version in API_VERSIONS:
        API_VERSIONS[version]["status"] = "deprecated"
        API_VERSIONS[version]["deprecation_date"] = deprecation_date
        API_VERSIONS[version]["sunset_date"] = sunset_date
        logger.warning(f"API version {version} marked as deprecated (sunset: {sunset_date})")

# Version migration helpers
def requires_version(version: str, min_version: str) -> bool:
    """Check if requested version meets minimum requirement"""
    return version >= min_version

def version_gate(func: Callable, min_version: str):
    """Decorator to gate functionality based on API version"""
    def wrapper(*args, **kwargs):
        request = kwargs.get('request')
        if request:
            api_version = get_api_version(request)
            if not requires_version(api_version, min_version):
                raise HTTPException(
                    status_code=400,
                    detail=f"This endpoint requires API version {min_version} or higher. Current: {api_version}"
                )
        return func(*args, **kwargs)
    return wrapper