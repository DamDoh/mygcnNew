"""
Retry utility with exponential backoff for LLM calls.
"""
import asyncio
import logging
from functools import wraps

from pulse.exceptions import LLMServiceError, LLMTimeoutError
from pulse.config import PULSE_CONFIG

logger = logging.getLogger(__name__)


async def retry_with_backoff(
    coroutine_func,
    max_attempts: int = None,
    base_delay: float = None,
    max_delay: float = None,
    timeout: float = None,
    *args, **kwargs,
):
    """
    Execute an async function with exponential backoff retry.

    Args:
        coroutine_func: Async function to call
        max_attempts: Maximum retry attempts (default from config)
        base_delay: Initial delay between retries
        max_delay: Maximum delay between retries
        timeout: Per-attempt timeout in seconds
        *args, **kwargs: Passed to coroutine_func

    Returns:
        Result of coroutine_func

    Raises:
        LLMServiceError: After all retry attempts exhausted
    """
    max_attempts = max_attempts or PULSE_CONFIG.llm_retry_attempts
    base_delay = base_delay or PULSE_CONFIG.llm_retry_base_delay
    max_delay = max_delay or PULSE_CONFIG.llm_retry_max_delay
    timeout = timeout or PULSE_CONFIG.llm_call_timeout

    last_exception = None

    for attempt in range(max_attempts):
        try:
            result = await asyncio.wait_for(
                coroutine_func(*args, **kwargs),
                timeout=timeout,
            )
            return result
        except asyncio.TimeoutError:
            last_exception = LLMTimeoutError()
            logger.warning(f"Attempt {attempt + 1}/{max_attempts} timed out")
        except Exception as e:
            from pulse.exceptions import LLMServiceError
            last_exception = LLMServiceError(str(e))
            logger.warning(f"Attempt {attempt + 1}/{max_attempts} failed: {type(e).__name__}: {e}")

        if attempt < max_attempts - 1:
            delay = min(base_delay * (2 ** attempt), max_delay)
            logger.info(f"Retrying in {delay:.1f}s... (attempt {attempt + 2}/{max_attempts})")
            await asyncio.sleep(delay)

    logger.error(f"All {max_attempts} attempts failed. Last error: {type(last_exception).__name__}")
    raise last_exception