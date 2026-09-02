"""Provider-independent workflow interfaces."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..schemas.evaluation import EvaluationRequest, EvaluationResponse
from ..schemas.plan import CreatePlanRequest, ProjectPlan
from ..schemas.replan import ReplanRequest, ReplanResponse


@dataclass
class WorkflowContext:
    """Safe operational metadata passed to workflows."""

    correlation_id: str = ""
    workflow_mode: str = "fake"


class PlanningWorkflow(Protocol):
    """Generate a structured plan from a goal."""

    async def create_plan(
        self,
        request: CreatePlanRequest,
        context: WorkflowContext | None,
    ) -> ProjectPlan:
        ...

    async def resume_plan(
        self,
        thread_id: str,
        answer: str,
    ) -> ProjectPlan:
        """Resume a paused run with the user's answer. May raise
        ``AwaitingUserInputError`` if further clarification is needed."""
        ...


class EvaluationWorkflow(Protocol):
    """Evaluate a task submission against its rubric."""

    async def evaluate(
        self,
        request: EvaluationRequest,
        context: WorkflowContext | None,
    ) -> EvaluationResponse:
        ...


class ReplanningWorkflow(Protocol):
    """Propose plan changes while preserving completed work."""

    async def propose_replan(
        self,
        request: ReplanRequest,
        context: WorkflowContext | None,
    ) -> ReplanResponse:
        ...
