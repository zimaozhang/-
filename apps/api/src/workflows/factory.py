"""Workflow factory — creates fake or AI workflow instances."""

from __future__ import annotations

from dataclasses import dataclass

from ..ai import create_provider
from ..config import get_settings
from ..tools.tavily import build_web_search_fn
from ..tracing import setup_tracing
from .ai_evaluation import AIEvaluationWorkflow
from .fake_evaluation import FakeEvaluationWorkflow
from .fake_planning import FakePlanningWorkflow
from .fake_replanning import FakeReplanningWorkflow
from .interfaces import EvaluationWorkflow, PlanningWorkflow
from .planning.workflow import AIPlanningWorkflow


@dataclass
class Workflows:
    planning: PlanningWorkflow
    evaluation: EvaluationWorkflow
    replanning: FakeReplanningWorkflow


def create_workflows() -> Workflows:
    """Create workflow instances based on configuration.

    WORKFLOW_MODE=fake → all fake (no AI calls)
    WORKFLOW_MODE=ai → real planning + evaluation, fake replan
    """
    settings = get_settings()
    # 必须在编译 planning graph 之前配置 LangSmith，让 trace_stage 决定是否包裹各阶段函数。
    setup_tracing(settings)
    mode = settings.workflow_mode.lower()

    if mode == "fake":
        return Workflows(
            planning=FakePlanningWorkflow(),
            evaluation=FakeEvaluationWorkflow(),
            replanning=FakeReplanningWorkflow(),
        )

    if mode == "ai":
        provider = create_provider(settings)
        web_search_fn = build_web_search_fn(settings)
        return Workflows(
            planning=AIPlanningWorkflow(
                provider=provider,
                web_search_fn=web_search_fn,
                max_stages=settings.planning_max_stages,
                max_tasks=settings.planning_max_tasks,
                max_minutes=settings.planning_max_total_minutes,
                max_calls=settings.planning_max_calls,
                enable_clarification=True,
            ),
            evaluation=AIEvaluationWorkflow(provider),
            replanning=FakeReplanningWorkflow(),
        )

    raise ValueError(f"Unknown WORKFLOW_MODE: {mode!r}. Expected 'fake' or 'ai'.")
