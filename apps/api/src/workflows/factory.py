"""Workflow factory — creates fake or AI workflow instances."""

from __future__ import annotations

from dataclasses import dataclass

from ..ai import create_provider
from ..config import get_settings
from .fake_evaluation import FakeEvaluationWorkflow
from .fake_planning import FakePlanningWorkflow
from .fake_replanning import FakeReplanningWorkflow
from .interfaces import PlanningWorkflow
from .planning.workflow import AIPlanningWorkflow


@dataclass
class Workflows:
    planning: PlanningWorkflow
    evaluation: FakeEvaluationWorkflow
    replanning: FakeReplanningWorkflow


def create_workflows() -> Workflows:
    """Create workflow instances based on configuration.

    WORKFLOW_MODE=fake → all fake (no AI calls)
    WORKFLOW_MODE=ai → real planning, fake eval/replan
    """
    settings = get_settings()
    mode = settings.workflow_mode.lower()

    if mode == "fake":
        return Workflows(
            planning=FakePlanningWorkflow(),
            evaluation=FakeEvaluationWorkflow(),
            replanning=FakeReplanningWorkflow(),
        )

    if mode == "ai":
        provider = create_provider(settings)
        return Workflows(
            planning=AIPlanningWorkflow(provider=provider),
            evaluation=FakeEvaluationWorkflow(),
            replanning=FakeReplanningWorkflow(),
        )

    raise ValueError(f"Unknown WORKFLOW_MODE: {mode!r}. Expected 'fake' or 'ai'.")
