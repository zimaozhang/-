"""Tests for retry policy — exponential backoff, jitter, exhaustion."""

import asyncio

import pytest

from src.ai.errors import (
    AIAuthenticationError,
    AIConnectionError,
    AIRateLimitError,
    AIRetryExhaustedError,
    AITimeoutError,
    AIUnavailableError,
)
from src.ai.retry import RetryPolicy


class TestRetryPolicy:
    def test_is_retryable_transient(self) -> None:
        policy = RetryPolicy()
        assert policy.is_retryable(AITimeoutError()) is True
        assert policy.is_retryable(AIConnectionError()) is True
        assert policy.is_retryable(AIRateLimitError()) is True
        assert policy.is_retryable(AIUnavailableError()) is True

    def test_is_not_retryable_auth(self) -> None:
        policy = RetryPolicy()
        assert policy.is_retryable(AIAuthenticationError()) is False
        assert policy.is_retryable(ValueError("bad")) is False

    def test_cancellation_not_retryable(self) -> None:
        policy = RetryPolicy()
        assert policy.is_retryable(asyncio.CancelledError()) is False

    async def test_success_on_first_attempt(self) -> None:
        policy = RetryPolicy(max_attempts=3)
        async def succeed():
            return "ok"
        result = await policy.execute(succeed)
        assert result == "ok"

    async def test_transient_then_success(self) -> None:
        calls = [0]

        async def flaky():
            calls[0] += 1
            if calls[0] < 2:
                raise AITimeoutError("transient")
            return "success"

        policy = RetryPolicy(max_attempts=3, base_delay_seconds=0.001)
        result = await policy.execute(flaky)
        assert result == "success"
        assert calls[0] == 2

    async def test_retry_exhaustion(self) -> None:
        async def always_fails():
            raise AITimeoutError("persistent")

        policy = RetryPolicy(max_attempts=2, base_delay_seconds=0.001)
        with pytest.raises(AIRetryExhaustedError) as exc:
            await policy.execute(always_fails)
        assert exc.value.attempts == 3  # 1 initial + 2 retries

    async def test_non_retryable_not_retried(self) -> None:
        calls = [0]

        async def auth_fail():
            calls[0] += 1
            raise AIAuthenticationError("bad key")

        policy = RetryPolicy(max_attempts=5, base_delay_seconds=0.001)
        with pytest.raises(AIAuthenticationError):
            await policy.execute(auth_fail)
        assert calls[0] == 1  # only one attempt

    def test_delay_progression(self) -> None:
        policy = RetryPolicy(max_attempts=5, base_delay_seconds=1.0, random_fn=lambda: 0.5)
        d1 = policy._delay(1)
        d2 = policy._delay(2)
        d3 = policy._delay(3)
        # With random=0.5, jitter factor = 0.75 + 0.5*0.5 = 1.0
        # delay = base * 2^(attempt-1) * 1.0
        assert d1 == pytest.approx(1.0)
        assert d2 == pytest.approx(2.0)
        assert d3 == pytest.approx(4.0)

    async def test_cancellation_during_backoff(self) -> None:
        async def always_fails():
            raise AITimeoutError("persistent")

        policy = RetryPolicy(max_attempts=5, base_delay_seconds=10.0)

        async def run_and_cancel():
            task = asyncio.create_task(policy.execute(always_fails))
            await asyncio.sleep(0.01)  # Let it reach the first sleep
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task

        await run_and_cancel()

    def test_invalid_config(self) -> None:
        with pytest.raises(ValueError):
            RetryPolicy(max_attempts=-1)
        with pytest.raises(ValueError):
            RetryPolicy(base_delay_seconds=0)
