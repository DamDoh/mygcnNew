"""
Input Validation Utilities for GCN
Centralized validation functions and constants
"""
import re
import logging
from typing import Optional, List, Any
from datetime import datetime

logger = logging.getLogger(__name__)

# Password validation regex
PASSWORD_PATTERN = r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]+$'

# Email regex (RFC 5322 simplified)
EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

# Valid sectors
VALID_SECTORS = {'A', 'B', 'C', 'D', 'E', 'F', 'G'}

# Valid regions
VALID_REGIONS = {
    'africa', 'asia', 'europe', 'north_america', 
    'south_america', 'oceania', 'middle_east'
}


class ValidationError(Exception):
    """Custom validation error"""
    pass


def validate_email(email: str) -> bool:
    """
    Validate email format.
    
    Args:
        email: Email address to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not email or len(email) > 254:
        return False
    return bool(re.match(EMAIL_PATTERN, email))


def validate_password(password: str, min_length: int = 8) -> tuple[bool, Optional[str]]:
    """
    Validate password strength.
    
    Args:
        password: Password to validate
        min_length: Minimum required length
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not password:
        return False, "Password is required"
    
    if len(password) < min_length:
        return False, f"Password must be at least {min_length} characters"
    
    if len(password) > 128:
        return False, "Password is too long (max 128 characters)"
    
    if not re.match(PASSWORD_PATTERN, password):
        return False, "Password must contain uppercase, lowercase, number, and special character"
    
    return True, None


def validate_user_id(user_id: str) -> bool:
    """
    Validate user ID format.
    
    Args:
        user_id: User ID to validate
        
    Returns:
        True if valid format
    """
    if not user_id:
        return False
    # User ID should be alphanumeric with optional underscores, 20-50 chars
    return bool(re.match(r'^[a-zA-Z0-9_]{20,50}$', user_id))


def validate_sector(sector: str) -> bool:
    """
    Validate sector code.
    
    Args:
        sector: Single letter sector code
        
    Returns:
        True if valid
    """
    return sector.upper() in VALID_SECTORS


def validate_region(region: str) -> bool:
    """
    Validate region code.
    
    Args:
        region: Region name
        
    Returns:
        True if valid
    """
    return region.lower() in VALID_REGIONS


def sanitize_string(value: str, max_length: Optional[int] = None) -> str:
    """
    Sanitize user input string.
    
    Args:
        value: String to sanitize
        max_length: Optional maximum length
        
    Returns:
        Sanitized string
    """
    if not value:
        return ""
    
    # Strip whitespace
    value = value.strip()
    
    # Remove control characters
    value = ''.join(char for char in value if ord(char) >= 32 or char in '\n\r\t')
    
    # Apply max length
    if max_length and len(value) > max_length:
        value = value[:max_length]
    
    return value


def validate_required_fields(data: dict, required_fields: List[str]) -> tuple[bool, Optional[str]]:
    """
    Validate that all required fields are present and non-empty.
    
    Args:
        data: Dictionary to validate
        required_fields: List of required field names
        
    Returns:
        Tuple of (is_valid, missing_field)
    """
    for field in required_fields:
        if field not in data or not data[field]:
            return False, field
    return True, None


def validate_iso_datetime(date_string: str) -> bool:
    """
    Validate ISO datetime format.
    
    Args:
        date_string: ISO format datetime string
        
    Returns:
        True if valid
    """
    try:
        datetime.fromisoformat(date_string.replace('Z', '+00:00'))
        return True
    except (ValueError, AttributeError):
        return False
