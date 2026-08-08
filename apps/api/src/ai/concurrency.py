"""Process-local concurrency guard via async semaphore.

Enforces AI_MAX_CONCURRENT_REQUESTS. Cancel-safe: the semaphore is always
released after both success and failure.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from .logging import log_concurrency_wait


class ConcurrencyGuard:
    """Async semaphore that limits concurrent AI provider calls."""

    def __init__(self, max_concurrent: int) -> None:
        if max_concurrent < 1:
            raise ValueError("max_concurrent must be >= 1")
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self.max_concurrent = max_concurrent

    @property
    def available(self) -> int:
        """Number of permits currently available (approximate)."""
        return self._semaphore._value

    @asynccontextmanager
    async def acquire(self, correlation_id: str = "") -> AsyncIterator[None]:
        """Acquire a concurrency slot, releasing it after the block completes.

        The slot is released on cancellation, error, and success.
        """
        start = time.monotonic()
        await self._semaphore.acquire()
        try:
            wait_ms = (time.monotonic() - start) * 1000
            log_concurrency_wait(correlation_id, wait_ms)
            yield
        finally:
            self._semaphore.release()
