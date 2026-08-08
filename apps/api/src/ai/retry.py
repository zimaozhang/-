"""Bounded retry policy with exponential backoff and jitter.

Only transient failures are retried. The sleep function and random source
are injectable so tests can run deterministically.
"""

from __future__ import annotations

import asyncio
import random
from collections.abc import Callable, Coroutine

from .errors import AIConnectionError, AIRateLimitError, AIRetryExhaustedError, AITimeoutError, AIUnavailableError


class RetryPolicy:
    """Configurable retry policy for AI provider calls."""

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay_seconds: float = 1.0,
        *,
        sleep_fn: Callable[[float], Coroutine] | None = None,
        random_fn: Callable[[], float] | None = None,
    ) -> None:
        if max_attempts < 0:
            raise ValueError("max_attempts must be >= 0")
        if base_delay_seconds <= 0:
            raise ValueError("base_delay_seconds must be > 0")
        self.max_attempts = max_attempts
        self.base_delay_seconds = base_delay_seconds
        self._sleep = sleep_fn or asyncio.sleep
        self._random = random_fn or random.random

    def _delay(self, attempt: int) -> float:
        """Exponential backoff with jitter: base * 2^(attempt-1) * (0.75 + random*0.5)."""
        return self.base_delay_seconds * (2 ** (attempt - 1)) * (0.75 + self._random() * 0.5)

    def is_retryable(self, error: BaseException) -> bool:
        """Return True if this error type should be retried."""
        if isinstance(error, asyncio.CancelledError):
            return False
        if isinstance(error, (AIConnectionError, AITimeoutError, AIRateLimitError, AIUnavailableError)):
            return True
        return False

    async def execute(
        self,
        fn: Callable[[], Coroutine],
        *,
        correlation_id: str = "",
    ):
        """Execute *fn*, retrying on transient failures up to max_attempts.

        Raises AIRetryExhaustedError if all attempts are exhausted.
        Re-raises the original exception if it is not retryable.
        """
        from .logging import log_retry_scheduled

        last_error: BaseException | None = None

        for attempt in range(1, self.max_attempts + 2):  # +2 because attempt 1 is the first try
            try:
                return await fn()
            except Exception as exc:
                last_error = exc
                if not self.is_retryable(exc):
                    raise
                if attempt > self.max_attempts:
                    raise AIRetryExhaustedError(
                        message=f"Retries exhausted after {attempt} attempts",
                        attempts=attempt,
                    ) from exc
                delay = self._delay(attempt)
                log_retry_scheduled(correlation_id, attempt, delay, type(exc).__name__)
                await self._sleep(delay)

        # Should be unreachable
        raise AIRetryExhaustedError(message="Retries exhausted") from last_error
