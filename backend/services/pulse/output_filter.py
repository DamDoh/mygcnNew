"""
Output Content Filter
Sanitizes AI responses before delivery to users.
Detects and redacts PII, profanity, and compliance-sensitive content.
"""
import re
import logging

logger = logging.getLogger(__name__)


# Patterns that should never appear in AI output
BLOCKED_PATTERNS = [
    # Email addresses
    r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
    # Phone numbers (international formats)
    r'\+?\d{1,3}[\s.-]?\d{1,14}',
    # SSN patterns (US)
    r'\b\d{3}-\d{2}-\d{4}\b',
    # Credit card patterns
    r'\b\d{4}[\s.-]?\d{4}[\s.-]?\d{4}[\s.-]?\d{4}\b',
    # IP addresses
    r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
    # URLs pointing to internal/infrastructure
    r'https?://\d+\.\d+\.\d+\.\d+',
    # Private key patterns
    r'-----BEGIN\s+(RSA |EC )?PRIVATE KEY-----',
]


PROFANITY_WORDS = {
    # Basic profanity filter - extend as needed
    'fuck', 'shit', 'asshole', 'bitch', 'bastard', 'damn', 'cunt',
    'dick', 'piss', 'crap', 'fag', 'nigger', 'slut', 'whore', 'twat',
    'wanker', 'bollocks', 'arse', 'frigging', 'screw', 'screwed',
}


def filter_output(content: str) -> str:
    """Filter AI output for PII, profanity, and sensitive content."""
    if not content or not isinstance(content, str):
        return content

    filtered = content

    # Block PII patterns
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, filtered, re.IGNORECASE):
            filtered = re.sub(pattern, '[REDACTED]', filtered, flags=re.IGNORECASE)
            logger.warning(f"PII redacted from AI output (pattern: {pattern[:30]}...)")

    # Basic profanity filter
    words = re.findall(r'\b\w+\b', filtered.lower())
    for word in words:
        if word in PROFANITY_WORDS:
            # Replace with asterisks preserving length
            filtered = re.sub(
                rf'\b{re.escape(word)}\b',
                '*' * len(word),
                filtered,
                flags=re.IGNORECASE
            )
            logger.warning(f"Profanity filtered from AI output")

    return filtered


def filter_json_output(data: dict, keys_to_filter: list = None) -> dict:
    """Recursively filter string values in a dict/JSON structure."""
    if keys_to_filter is None:
        keys_to_filter = ['response', 'content', 'message', 'text', 'draft', 'reply']

    if isinstance(data, dict):
        result = {}
        for k, v in data.items():
            if k in keys_to_filter and isinstance(v, str):
                result[k] = filter_output(v)
            elif isinstance(v, (dict, list)):
                result[k] = filter_json_output(v, keys_to_filter)
            else:
                result[k] = v
        return result
    elif isinstance(data, list):
        return [filter_json_output(item, keys_to_filter) for item in data]
    return data