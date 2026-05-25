"""
Security utilities for GCN Backend
Input sanitization, validation, and protection against common attacks
"""
import re
import logging
import html
import uuid
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# MongoDB operator patterns to detect injection attempts
MONGO_OPERATORS = [
    r'^\$',
    r'\{\s*\$',
    r'\$where',
    r'\$function',
    r'\$eval',
    r'\$text',
    r'\$search',
    r'\$where',
    r'\$expr',
]

# SQL injection patterns (for logging/alerting)
SQL_INJECTION_PATTERNS = [
    r'(?i)(union\s+select|select\s+.*\s+from|insert\s+into|update\s+.*\s+set|delete\s+from|drop\s+table|truncate\s+table)',
    r'(?i)(--|#|/\*|\*/|xp_cmdshell|sp_executesql)',
    r'(?i)(or\s+1=1|and\s+1=1|\'or\'|\'and\')',
]

# Compile patterns for efficiency
_MONGO_PATTERNS = [re.compile(p, re.IGNORECASE) for p in MONGO_OPERATORS]
_SQL_PATTERNS = [re.compile(p, re.IGNORECASE) for p in SQL_INJECTION_PATTERNS]


def sanitize_input(value: str, allow_html: bool = False) -> str:
    """
    Sanitize user input to prevent NoSQL/SQL injection and XSS.

    Args:
        value: User input string
        allow_html: If False, strips all HTML tags

    Returns:
        Sanitized string safe for database queries and display
    """
    if not value:
        return value

    # Check for MongoDB operator injection attempts
    for pattern in _MONGO_PATTERNS:
        if pattern.search(value):
            logger.warning(f"Potential MongoDB injection attempt detected: {value[:50]}")
            value = re.sub(r'\$', r'\\$', value)

    # Check for SQL injection patterns (log only - we use parameterized queries)
    for pattern in _SQL_PATTERNS:
        if pattern.search(value):
            logger.warning(f"Potential SQL injection pattern detected: {value[:50]}")

    # Strip HTML if not allowed
    if not allow_html:
        value = html.escape(value)

    # Remove other potentially dangerous characters for plain text fields
    # Allow alphanumeric, spaces, and common punctuation
    sanitized = re.sub(r'[^\w\s@.\-_,:;()!?/]', '', value)

    return sanitized.strip()


def sanitize_html(html_content: str) -> str:
    """
    Sanitize HTML content to prevent XSS.
    Currently escapes all tags - in production use bleach or similar.

    Args:
        html_content: HTML string to sanitize

    Returns:
        Sanitized HTML safe for rendering
    """
    if not html_content:
        return ""
    return html.escape(html_content)


def sanitize_url(url: str) -> str:
    """
    Sanitize and validate URL.

    Args:
        url: URL string to validate

    Returns:
        Sanitized URL or empty string if invalid
    """
    if not url:
        return ""
    try:
        parsed = urlparse(url)
        # Only allow http/https schemes
        if parsed.scheme not in ('http', 'https'):
            return ""
        # Basic URL sanity check
        if not parsed.netloc:
            return ""
        return url
    except Exception:
        return ""


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal.

    Args:
        filename: Original filename

    Returns:
        Safe filename with only alphanumeric, dash, underscore, dot
    """
    if not filename:
        return "file"
    # Remove directory components
    filename = filename.split('/')[-1]
    filename = filename.split('\\')[-1]
    # Allow only safe characters
    filename = re.sub(r'[^\w\-_.]', '_', filename)
    # Ensure not empty after sanitization
    if not filename or filename in ('.', '..'):
        return "file"
    return filename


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

    # UUID format check (36 characters with hyphens)
    if len(user_id) == 36 and user_id.count('-') == 4:
        try:
            uuid.UUID(user_id)
            return True
        except ValueError:
            return False

    # Custom ID format (alphanumeric, 8-64 chars)
    if 8 <= len(user_id) <= 64 and user_id.replace('_', '').replace('-', '').isalnum():
        return True

    return False


def validate_email(email: str) -> bool:
    """
    Validate email format.

    Args:
        email: Email address to validate

    Returns:
        True if valid email format
    """
    if not email:
        return False

    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_phone(phone: str) -> bool:
    """
    Validate E.164 phone format.

    Args:
        phone: Phone number string

    Returns:
        True if valid format
    """
    if not phone:
        return False

    pattern = r'^\+[1-9]\d{6,14}$'
    return re.match(pattern, phone) is not None


def sanitize_dict_values(data: dict, allow_html: bool = False) -> dict:
    """
    Recursively sanitize all string values in a dictionary.

    Args:
        data: Dictionary with potentially unsanitized values
        allow_html: If False, strips all HTML tags

    Returns:
        Dictionary with sanitized string values
    """
    if not data:
        return data

    result = {}
    for key, value in data.items():
        if isinstance(value, str):
            result[key] = sanitize_input(value, allow_html)
        elif isinstance(value, dict):
            result[key] = sanitize_dict_values(value, allow_html)
        elif isinstance(value, list):
            result[key] = [
                sanitize_input(v, allow_html) if isinstance(v, str) else v
                for v in value
            ]
        else:
            result[key] = value

    return result


def validate_sector(sector: str) -> bool:
    """Validate sector code is one of the 7 allowed sectors"""
    return sector in ('A', 'B', 'C', 'D', 'E', 'F', 'G')
