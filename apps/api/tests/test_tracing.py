"""Tests for the optional LangSmith tracing integration."""

from __future__ import annotations

import os

import pytest

from src import tracing
from src.config import Settings

_LANGSMITH_VARS = (
    "LANGCHAIN_TRACING_V2",
    "LANGCHAIN_API_KEY",
    "LANGCHAIN_PROJECT",
    "LANGCHAIN_ENDPOINT",
)


def _reset() -> None:
    tracing._initialized = False
    tracing._enabled = False
    for var in _LANGSMITH_VARS:
        os.environ.pop(var, None)


@pytest.fixture(autouse=True)
def _isolate_tracing():
    """Reset tracing globals + env vars before and after each test."""
    _reset()
    yield
    _reset()


def test_disabled_by_default():
    assert tracing.setup_tracing(Settings(langsmith_enabled=False)) is False
    assert tracing._enabled is False


def test_enabled_without_key_stays_off():
    assert tracing.setup_tracing(Settings(langsmith_enabled=True, langsmith_api_key="")) is False
    assert "LANGCHAIN_TRACING_V2" not in os.environ


def test_enabled_sets_env_vars():
    settings = Settings(
        langsmith_enabled=True,
        langsmith_api_key="lsv2_test_key",
        langsmith_project="my-project",
        langsmith_endpoint="https://smith.example.com",
    )
    assert tracing.setup_tracing(settings) is True
    assert os.environ["LANGCHAIN_TRACING_V2"] == "true"
    assert os.environ["LANGCHAIN_API_KEY"] == "lsv2_test_key"
    assert os.environ["LANGCHAIN_PROJECT"] == "my-project"
    assert os.environ["LANGCHAIN_ENDPOINT"] == "https://smith.example.com"


def test_trace_stage_is_noop_when_disabled():
    def stage_fn(value: int) -> int:
        return value + 1

    # Disabled (default) → returns the exact same function, no wrapping.
    assert tracing.trace_stage("stage", stage_fn) is stage_fn


def test_trace_stage_wraps_when_enabled():
    tracing.setup_tracing(Settings(langsmith_enabled=True, langsmith_api_key="lsv2_test_key"))

    def stage_fn(value: int) -> int:
        return value

    # Enabled → returns a traceable wrapper (we do NOT invoke it here — that
    # would create a run and attempt an external LangSmith send).
    wrapped = tracing.trace_stage("stage", stage_fn)
    assert wrapped is not stage_fn
