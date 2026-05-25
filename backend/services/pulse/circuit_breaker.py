"""
Circuit Breaker for LLM Services
Prevents cascading failures when the LLM provider is degraded or unreachable.
"""
import asyncio
import logging
import time
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    CLOSED = "closed"       # Normal operation
    OPEN = "open"           # Failing — reject requests
    HALF_OPEN = "half_open" # Testing recovery


class LLMCircuitBreaker:
    """
    Circuit breaker pattern for LLM service calls.

    States:
    - CLOSED: Requests pass through. Failures are counted.
    - OPEN: All requests are rejected immediately for `recovery_timeout` seconds.
    - HALF_OPEN: One test request is allowed. If it succeeds, go to CLOSED. If it fails, go back to OPEN.

    Thresholds:
    - failure_threshold: Number of failures in `window_seconds` to trip the circuit
    - recovery_timeout: Seconds to wait before attempting recovery (HALF_OPEN)
    - window_seconds: Rolling window for counting failures
    """

    _instances: dict[str, "LLMCircuitBreaker"] = {}

    @classmethod
    def get(cls, name: str = "default", **kwargs) -> "LLMCircuitBreaker":
        """Get or create a named circuit breaker instance."""
        if name not in cls._instances:
            cls._instances[name] = LLMCircuitBreaker(name=name, **kwargs)
        return cls._instances[name]

    def __init__(
        self,
        name: str = "default",
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        window_seconds: int = 120,
        half_open_max_calls: int = 1,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.window_seconds = window_seconds
        self.half_open_max_calls = half_open_max_calls

        self._state = CircuitState.CLOSED
        self._failures: list[float] = []
        self._last_failure_time: Optional[float] = None
        self._half_open_calls = 0
        self._lock = asyncio.Lock()

    @property
    def state(self) -> CircuitState:
        return self._state

    @property
    def is_closed(self) -> bool:
        return self._state == CircuitState.CLOSED

    @property
    def is_open(self) -> bool:
        return self._state == CircuitState.OPEN

    def _clean_old_failures(self, now: float):
        """Remove failures outside the rolling window."""
        cutoff = now - self.window_seconds
        self._failures = [t for t in self._failures if t > cutoff]

    async def acquire(self) -> bool:
        """
        Check if the circuit allows a request through.
        Returns True if request is allowed, False if rejected.
        """
        async with self._lock:
            now = time.time()
            self._clean_old_failures(now)

            if self._state == CircuitState.CLOSED:
                return True

            if self._state == CircuitState.OPEN:
                # Check if recovery timeout has elapsed
                if (
                    self._last_failure_time
                    and now - self._last_failure_time >= self.recovery_timeout
                ):
                    self._state = CircuitState.HALF_OPEN
                    self._half_open_calls = 0
                    logger.info(f"Circuit breaker '{self.name}': entering HALF_OPEN")
                    return True
                return False

            if self._state == CircuitState.HALF_OPEN:
                if self._half_open_calls < self.half_open_max_calls:
                    self._half_open_calls += 1
                    return True
                return False

            return False

    async def record_success(self):
        """Record a successful call."""
        async with self._lock:
            if self._state == CircuitState.HALF_OPEN:
                # Recovery succeeded — close the circuit
                self._state = CircuitState.CLOSED
                self._failures.clear()
                self._half_open_calls = 0
                logger.info(f"Circuit breaker '{self.name}': recovered, now CLOSED")

    async def record_failure(self):
        """Record a failed call."""
        async with self._lock:
            self._failures.append(time.time())
            self._clean_old_failures(time.time())

            if self._state == CircuitState.HALF_OPEN:
                # Recovery failed — reopen
                self._state = CircuitState.OPEN
                self._last_failure_time = time.time()
                logger.warning(f"Circuit breaker '{self.name}': recovery failed, back to OPEN")
                return

            if len(self._failures) >= self.failure_threshold:
                self._state = CircuitState.OPEN
                self._last_failure_time = time.time()
                logger.error(
                    f"Circuit breaker '{self.name}': tripped OPEN after "
                    f"{len(self._failures)} failures"
                )

    def reset(self):
        """Manually reset the circuit to CLOSED."""
        self._state = CircuitState.CLOSED
        self._failures.clear()
        self._half_open_calls = 0


async def call_with_circuit_breaker(
    coroutine_func,
    circuit_name: str = "default",
    fallback_return=None,
    **kwargs,
):
    """
    Execute an async function through a circuit breaker.

    Args:
        coroutine_func: Async function to call
        circuit_name: Named circuit breaker instance
        fallback_return: Value to return if circuit is open
        **kwargs: Passed to coroutine_func

    Returns:
        Result of coroutine_func, or fallback_return if circuit is open
    """
    breaker = LLMCircuitBreaker.get(circuit_name)

    if not await breaker.acquire():
        logger.warning(f"Circuit breaker '{circuit_name}': request rejected (OPEN)")
        raise LLMServiceError(
            f"Service temporarily unavailable (circuit breaker open)"
        )

    try:
        result = await coroutine_func(**kwargs)
        await breaker.record_success()
        return result
    except asyncio.TimeoutError:
        await breaker.record_failure()
        raise LLMTimeoutError()
    except Exception as e:
        await breaker.record_failure()
        raise LLMServiceError(f"LLM call failed: {type(e).__name__}") from e