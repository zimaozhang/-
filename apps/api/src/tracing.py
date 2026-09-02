"""Optional LangSmith tracing.

Tracing is **off by default**. Enable it with the ``langsmith_enabled`` +
``langsmith_api_key`` settings (see :mod:`.config`). When enabled:

- LangGraph/LangChain runs are auto-traced (the compiled planning graph, the
  ``react`` agent, and the ``DoneAIChatModel`` LLM calls) — LangChain reads the
  standard ``LANGCHAIN_*`` env vars set by :func:`setup_tracing`.
- The provider-neutral structured stages (safety / normalize / spec / plan /
  critic / finalize / evaluate) are wrapped with :func:`trace_stage`, so each
  appears as a named run nested under its graph node. These stages bypass
  LangChain entirely (they call ``AIProvider.generate_structured`` directly), so
  without this wrapper they would be invisible to LangSmith.

Privacy: enabling tracing exports prompts, responses and metadata to LangSmith
(SaaS or a self-hosted endpoint). It stays opt-in and is never enabled in tests,
which must not call external services (AGENTS.md).
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable

from langsmith import traceable

from .config import Settings

logger = logging.getLogger(__name__)

_initialized = False
_enabled = False


def setup_tracing(settings: Settings) -> bool:
    """Configure LangSmith from settings. Idempotent; safe to call repeatedly.

    Returns ``True`` when tracing is active for this process. Must be called
    before the planning graph is compiled so :func:`trace_stage` can decide
    whether to wrap the stage functions (which are wrapped once, at build time).
    """
    global _initialized, _enabled
    if _initialized:
        return _enabled

    _initialized = True
    if not settings.langsmith_enabled:
        return False

    if not settings.langsmith_api_key:
        logger.warning(
            "langsmith_enabled is true but langsmith_api_key is empty — tracing disabled"
        )
        return False

    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project or "doneai"
    if settings.langsmith_endpoint:
        os.environ["LANGCHAIN_ENDPOINT"] = settings.langsmith_endpoint

    _enabled = True
    logger.info(
        "LangSmith tracing enabled (project=%s)",
        settings.langsmith_project or "doneai",
    )
    return True


def trace_stage[F: Callable](name: str, func: F) -> F:
    """Wrap a planning/evaluation stage so it shows as a named LangSmith run.

    When tracing is disabled (the default), returns ``func`` unchanged, so tests
    and normal operation incur zero LangSmith overhead and never touch the
    network.
    """
    if not _enabled:
        return func
    return traceable(func, name=name, run_type="chain")  # type: ignore[return-value]


__all__ = ["setup_tracing", "trace_stage"]
