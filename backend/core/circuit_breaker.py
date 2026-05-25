"""
Circuit Breaker Pattern for GCN
Provides resilience against external service failures
"""
import asyncio
import logging
import time
from enum import Enum
from typing import Dict, Any, Optional, Callable, Awaitable
from dataclasses import dataclass
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered

@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker"""
    failure_threshold: int = 5  # Failures before opening
    recovery_timeout: int = 60  # Seconds before trying half-open
    expected_exception: tuple = (Exception,)  # Exception types to count as failures
    success_threshold: int = 2  # Successes needed to close circuit
    timeout: float = 10.0  # Request timeout
    name: str = "default"

class CircuitBreaker:
    """
    Circuit breaker implementation for external service calls.
    Prevents cascading failures by failing fast when services are down.
    """

    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[float] = None
        self.logger = logging.getLogger(f"{__name__}.{config.name}")

    async def call(self, func: Callable[..., Awaitable[Any]], *args, **kwargs) -> Any:
        """
        Execute function with circuit breaker protection

        Args:
            func: Async function to call
            *args: Arguments for function
            **kwargs: Keyword arguments for function

        Returns:
            Function result

        Raises:
            CircuitBreakerOpenException: If circuit is open
            Exception: Original function exceptions
        """
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
                self.logger.info(f"Circuit breaker {self.config.name} entering half-open state")
            else:
                raise CircuitBreakerOpenException(
                    f"Circuit breaker {self.config.name} is OPEN",
                    retry_after=self._get_retry_after()
                )

        try:
            # Execute with timeout
            result = await asyncio.wait_for(
                func(*args, **kwargs),
                timeout=self.config.timeout
            )

            # Success handling
            self._on_success()
            return result

        except self.config.expected_exception as e:
            # Failure handling
            self._on_failure()
            raise e

    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0

        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.config.success_threshold:
                self._close_circuit()
        else:
            self.success_count = 0

    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        self.success_count = 0

        if self.failure_count >= self.config.failure_threshold:
            self._open_circuit()

    def _open_circuit(self):
        """Open the circuit breaker"""
        self.state = CircuitState.OPEN
        self.logger.warning(f"Circuit breaker {self.config.name} OPENED after {self.failure_count} failures")

    def _close_circuit(self):
        """Close the circuit breaker"""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.logger.info(f"Circuit breaker {self.config.name} CLOSED - service recovered")

    def _should_attempt_reset(self) -> bool:
        """Check if we should attempt to reset the circuit"""
        if self.last_failure_time is None:
            return False

        elapsed = time.time() - self.last_failure_time
        return elapsed >= self.config.recovery_timeout

    def _get_retry_after(self) -> int:
        """Get seconds until next retry attempt"""
        if self.last_failure_time is None:
            return self.config.recovery_timeout

        elapsed = time.time() - self.last_failure_time
        remaining = self.config.recovery_timeout - elapsed
        return max(0, int(remaining))

    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics"""
        return {
            "name": self.config.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
            "retry_after": self._get_retry_after()
        }

class CircuitBreakerOpenException(Exception):
    """Exception raised when circuit breaker is open"""

    def __init__(self, message: str, retry_after: int = 0):
        super().__init__(message)
        self.retry_after = retry_after

# Global circuit breaker registry
circuit_breakers: Dict[str, CircuitBreaker] = {}

def get_or_create_circuit_breaker(name: str, config: CircuitBreakerConfig = None) -> CircuitBreaker:
    """
    Get or create a circuit breaker instance

    Args:
        name: Circuit breaker name
        config: Configuration (uses defaults if not provided)

    Returns:
        CircuitBreaker instance
    """
    if name not in circuit_breakers:
        if config is None:
            config = CircuitBreakerConfig(name=name)
        circuit_breakers[name] = CircuitBreaker(config)

    return circuit_breakers[name]

# Pre-configured circuit breakers for common services
OPENAI_BREAKER = get_or_create_circuit_breaker(
    "openai",
    CircuitBreakerConfig(
        name="openai",
        failure_threshold=3,
        recovery_timeout=30,
        timeout=15.0
    )
)

STRIPE_BREAKER = get_or_create_circuit_breaker(
    "stripe",
    CircuitBreakerConfig(
        name="stripe",
        failure_threshold=5,
        recovery_timeout=60,
        timeout=10.0
    )
)

EMAIL_BREAKER = get_or_create_circuit_breaker(
    "email",
    CircuitBreakerConfig(
        name="email",
        failure_threshold=3,
        recovery_timeout=120,
        timeout=30.0
    )
)

GITHUB_BREAKER = get_or_create_circuit_breaker(
    "github",
    CircuitBreakerConfig(
        name="github",
        failure_threshold=3,
        recovery_timeout=60,
        timeout=10.0
    )
)

# Circuit breaker decorator
def circuit_breaker(breaker_name: str):
    """
    Decorator to apply circuit breaker to a function

    Usage:
    @circuit_breaker("openai")
    async def call_openai_api():
        # API call here
        pass
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            breaker = get_or_create_circuit_breaker(breaker_name)
            return await breaker.call(func, *args, **kwargs)
        return wrapper
    return decorator

# Convenience functions for common external calls
@circuit_breaker("openai")
async def call_openai_api(*args, **kwargs):
    """Circuit breaker protected OpenAI API call"""
    # This would be implemented with actual OpenAI SDK
    # For now, it's a placeholder
    import httpx
    async with httpx.AsyncClient() as client:
        # Simulate API call
        await asyncio.sleep(0.1)  # Simulate network delay
        return {"response": "simulated"}

@circuit_breaker("stripe")
async def call_stripe_api(*args, **kwargs):
    """Circuit breaker protected Stripe API call"""
    # This would be implemented with actual Stripe SDK
    import httpx
    async with httpx.AsyncClient() as client:
        # Simulate API call
        await asyncio.sleep(0.1)
        return {"response": "simulated"}

@circuit_breaker("email")
async def send_email_via_api(*args, **kwargs):
    """Circuit breaker protected email API call"""
    from core.email_service import send_email
    return await send_email(*args, **kwargs)

# Circuit breaker monitoring
async def get_circuit_breaker_stats() -> Dict[str, Dict[str, Any]]:
    """Get statistics for all circuit breakers"""
    stats = {}
    for name, breaker in circuit_breakers.items():
        stats[name] = breaker.get_stats()
    return stats

async def reset_circuit_breaker(name: str):
    """Manually reset a circuit breaker to closed state"""
    if name in circuit_breakers:
        breaker = circuit_breakers[name]
        breaker.state = CircuitState.CLOSED
        breaker.failure_count = 0
        breaker.success_count = 0
        breaker.last_failure_time = None
        logger.info(f"Manually reset circuit breaker {name}")

# Health check integration
async def circuit_breaker_health_check() -> Dict[str, Any]:
    """Health check for circuit breakers"""
    stats = await get_circuit_breaker_stats()

    # Check if any critical circuit breakers are open
    critical_breakers = ["openai", "stripe", "email"]
    open_critical = []

    for name in critical_breakers:
        if name in stats and stats[name]["state"] == "open":
            open_critical.append(name)

    return {
        "circuit_breakers": stats,
        "open_critical": open_critical,
        "healthy": len(open_critical) == 0
    }