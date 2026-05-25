"""
Pulse AI Shared Exceptions
Standardized error types for the Pulse AI ecosystem.
"""


class PulseAIError(Exception):
    """Base exception for all Pulse AI errors."""

    def __init__(self, message: str, code: str = "PULSE_AI_ERROR", status: int = 500):
        self.message = message
        self.code = code
        self.status = status
        super().__init__(self.message)


class LLMServiceError(PulseAIError):
    """Raised when LLM service is unavailable or fails."""

    def __init__(self, message: str = "LLM service temporarily unavailable"):
        super().__init__(message, code="LLM_SERVICE_ERROR", status=503)


class LLMRateLimitError(PulseAIError):
    """Raised when LLM rate limit is exceeded."""

    def __init__(self, message: str = "AI daily request limit reached"):
        super().__init__(message, code="LLM_RATE_LIMIT", status=429)


class LLMTimeoutError(PulseAIError):
    """Raised when LLM call times out."""

    def __init__(self, message: str = "AI request timed out"):
        super().__init__(message, code="LLM_TIMEOUT", status=504)


class QuotaExceededError(PulseAIError):
    """Raised when user quota is exhausted."""

    def __init__(self, message: str = "Daily AI quota exceeded"):
        super().__init__(message, code="QUOTA_EXCEEDED", status=429)


class ContextAssemblyError(PulseAIError):
    """Raised when context assembly fails."""

    def __init__(self, message: str = "Failed to assemble user context"):
        super().__init__(message, code="CONTEXT_ERROR", status=500)


class RBACInitError(PulseAIError):
    """Raised when RBAC initialization fails (now fatal)."""

    def __init__(self, message: str = "RBAC initialization failed"):
        super().__init__(message, code="RBAC_INIT_ERROR", status=503)


class CacheError(PulseAIError):
    """Raised when cache operations fail critically."""

    def __init__(self, message: str = "Cache operation failed"):
        super().__init__(message, code="CACHE_ERROR", status=500)