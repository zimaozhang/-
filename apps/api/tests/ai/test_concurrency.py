"""Tests for async semaphore concurrency guard."""

import asyncio

import pytest

from src.ai.concurrency import ConcurrencyGuard


class TestConcurrencyGuard:
    async def test_acquire_and_release(self) -> None:
        guard = ConcurrencyGuard(max_concurrent=2)
        assert guard.available == 2

        async with guard.acquire("test"):
            assert guard.available == 1

        assert guard.available == 2

    async def test_enforces_limit(self) -> None:
        guard = ConcurrencyGuard(max_concurrent=1)
        running = 0
        max_seen = 0

        async def worker():
            nonlocal running, max_seen
            async with guard.acquire("test"):
                running += 1
                max_seen = max(max_seen, running)
                await asyncio.sleep(0.01)
                running -= 1

        tasks = [asyncio.create_task(worker()) for _ in range(5)]
        await asyncio.gather(*tasks)
        assert max_seen == 1  # Never exceeded

    async def test_release_on_error(self) -> None:
        guard = ConcurrencyGuard(max_concurrent=1)

        try:
            async with guard.acquire("test"):
                raise ValueError("test error")
        except ValueError:
            pass

        assert guard.available == 1  # Released despite error

    async def test_cancellation_releases(self) -> None:
        guard = ConcurrencyGuard(max_concurrent=1)

        async def hold_then_cancel():
            async with guard.acquire("test"):
                await asyncio.sleep(10)

        task = asyncio.create_task(hold_then_cancel())
        await asyncio.sleep(0.01)  # Let it acquire
        assert guard.available == 0
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        await asyncio.sleep(0.01)
        assert guard.available == 1  # Released on cancellation

    def test_invalid_max_concurrent(self) -> None:
        with pytest.raises(ValueError):
            ConcurrencyGuard(max_concurrent=0)
        with pytest.raises(ValueError):
            ConcurrencyGuard(max_concurrent=-1)
