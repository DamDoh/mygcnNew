"""
Standardized Error Response System for GCN API
Provides consistent error format across all endpoints
"""
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class ErrorDetail(BaseModel):
    """Standardized error detail structure"""
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: str

class ErrorResponse(BaseModel):
    """Standardized error response"""
    error: ErrorDetail

# Error code constants
ERROR_CODES = {
    # Authentication errors
    "AUTH_INVALID_CREDENTIALS": "Invalid email or password",
    "AUTH_EMAIL_NOT_VERIFIED": "Email verification required",
    "AUTH_ACCOUNT_LOCKED": "Account temporarily locked",
    "AUTH_TOKEN_EXPIRED": "Authentication token expired",
    "AUTH_TOKEN_INVALID": "Invalid authentication token",
    "AUTH_INSUFFICIENT_PERMISSIONS": "Insufficient permissions",

    # Validation errors
    "VALIDATION_INVALID_INPUT": "Invalid input data",
    "VALIDATION_MISSING_FIELD": "Required field is missing",
    "VALIDATION_INVALID_FORMAT": "Invalid data format",

    # Resource errors
    "RESOURCE_NOT_FOUND": "Requested resource not found",
    "RESOURCE_ALREADY_EXISTS": "Resource already exists",
    "RESOURCE_CONFLICT": "Resource conflict",

    # Rate limiting
    "RATE_LIMIT_EXCEEDED": "Too many requests",

    # System errors
    "SYSTEM_UNAVAILABLE": "Service temporarily unavailable",
    "SYSTEM_MAINTENANCE": "System under maintenance",

    # Business logic errors
    "BUSINESS_RULE_VIOLATION": "Business rule violation",
}

def create_error_response(
    status_code: int,
    error_code: str,
    custom_message: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> HTTPException:
    """
    Create a standardized HTTPException with consistent error format.

    Args:
        status_code: HTTP status code
        error_code: Error code from ERROR_CODES
        custom_message: Custom error message (overrides default)
        details: Additional error details

    Returns:
        HTTPException with standardized error body
    """
    message = custom_message or ERROR_CODES.get(error_code, "An error occurred")

    error_detail = ErrorDetail(
        code=error_code,
        message=message,
        details=details,
        timestamp=datetime.now(timezone.utc).isoformat()
    )

    # Log the error
    logger.warning(f"API Error [{status_code}]: {error_code} - {message}")

    return HTTPException(
        status_code=status_code,
        detail=error_detail.model_dump()
    )

# Convenience functions for common errors
def auth_error(error_code: str, custom_message: Optional[str] = None) -> HTTPException:
    """Authentication error (401)"""
    return create_error_response(401, error_code, custom_message)

def forbidden_error(error_code: str = "AUTH_INSUFFICIENT_PERMISSIONS", custom_message: Optional[str] = None) -> HTTPException:
    """Forbidden error (403)"""
    return create_error_response(403, error_code, custom_message)

def not_found_error(resource: str = "resource") -> HTTPException:
    """Not found error (404)"""
    return create_error_response(404, "RESOURCE_NOT_FOUND", f"{resource} not found")

def conflict_error(error_code: str = "RESOURCE_CONFLICT", custom_message: Optional[str] = None) -> HTTPException:
    """Conflict error (409)"""
    return create_error_response(409, error_code, custom_message)

def validation_error(custom_message: str, details: Optional[Dict[str, Any]] = None) -> HTTPException:
    """Validation error (400)"""
    return create_error_response(400, "VALIDATION_INVALID_INPUT", custom_message, details)

def rate_limit_error() -> HTTPException:
    """Rate limit exceeded (429)"""
    return create_error_response(429, "RATE_LIMIT_EXCEEDED")

def system_error(custom_message: str = "Service temporarily unavailable") -> HTTPException:
    """System error (500)"""
    return create_error_response(500, "SYSTEM_UNAVAILABLE", custom_message)