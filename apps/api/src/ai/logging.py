"""Privacy-safe structured logging for AI provider operations.

Rules:
- Never log full prompts, responses, goals, submissions, or auth headers.
- Log only correlation IDs, durations, status categories, retry counts.
- All log output goes through standard library ``logging`` with a
  ``doneai.ai`` logger so operators can control verbosity.
"""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

logger = logging.getLogger("doneai.ai")


def log_provider_selected(mode: str, model: str) -> None:
    logger.info("AI provider selected: mode=%s model=%s", mode, model)


def log_request_started(correlation_id: str, message_count: int, char_count: int) -> None:
    logger.debug(
        "AI request started: correlation_id=%s msg_count=%d char_count=%d",
        correlation_id,
        message_count,
        char_count,
    )


def log_request_completed(correlation_id: str, duration_ms: float, finish_reason: str | None) -> None:
    logger.info(
        "AI request completed: correlation_id=%s duration_ms=%.1f finish_reason=%s",
        correlation_id,
        duration_ms,
        finish_reason or "unknown",
    )


def log_request_failed(correlation_id: str, error_code: str, duration_ms: float) -> None:
    logger.warning(
        "AI request failed: correlation_id=%s error_code=%s duration_ms=%.1f",
        correlation_id,
        error_code,
        duration_ms,
    )


def log_retry_scheduled(correlation_id: str, attempt: int, delay_seconds: float, reason: str) -> None:
    logger.info(
        "AI retry scheduled: correlation_id=%s attempt=%d delay=%.2fs reason=%s",
        correlation_id,
        attempt,
        delay_seconds,
        reason,
    )


def log_structured_validation_failed(correlation_id: str, error_count: int) -> None:
    logger.warning(
        "AI structured validation failed: correlation_id=%s error_count=%d",
        correlation_id,
        error_count,
    )


def log_repair_attempted(correlation_id: str) -> None:
    logger.info("AI repair attempted: correlation_id=%s", correlation_id)


def log_repair_succeeded(correlation_id: str) -> None:
    logger.info("AI repair succeeded: correlation_id=%s", correlation_id)


def log_repair_failed(correlation_id: str, reason: str) -> None:
    logger.warning("AI repair failed: correlation_id=%s reason=%s", correlation_id, reason)


def log_concurrency_wait(correlation_id: str, wait_ms: float) -> None:
    if wait_ms > 10:  # Only log meaningful waits
        logger.debug(
            "AI concurrency wait: correlation_id=%s wait_ms=%.1f",
            correlation_id,
            wait_ms,
        )


@asynccontextmanager
async def track_request(correlation_id: str) -> AsyncIterator[None]:
    """Async context manager that logs request start, duration, and outcome."""
    started = time.monotonic()
    try:
        yield
        duration_ms = (time.monotonic() - started) * 1000
        logger.debug("AI request finished: correlation_id=%s duration_ms=%.1f", correlation_id, duration_ms)
    except Exception:
        duration_ms = (time.monotonic() - started) * 1000
        logger.warning("AI request errored: correlation_id=%s duration_ms=%.1f", correlation_id, duration_ms)
        raise
