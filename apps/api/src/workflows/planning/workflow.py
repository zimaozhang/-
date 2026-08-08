"""Bounded 6-stage AI planning workflow.

Stages: safety → normalize → plan → critique → finalize → assemble.
Each stage is a single bounded AI call (except safety which may be 0 calls).
"""

from __future__ import annotations

from ...ai import AIProvider
from ...schemas.plan import CreatePlanRequest, ProjectPlan
from ..interfaces import WorkflowContext
from .assembler import assemble_project_plan
from .context import PLANNING_CONTEXT_VERSION
from .critic import run_critic
from .errors import PlanningError, SafetyRejectionError
from .finalizer import run_finalizer
from .normalizer import run_normalizer
from .planner import run_planner
from .safety import run_safety_guard

# ── Configurable defaults ─────────────────────────────────────

DEFAULT_MAX_STAGES = 5
DEFAULT_MAX_TASKS = 30
DEFAULT_MAX_MINUTES = 2400  # 40 hours
DEFAULT_MAX_CRITERIA = 5
DEFAULT_MAX_CALLS = 5


class AIPlanningWorkflow:
    """Real AI planning workflow using the configured provider."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        max_stages: int = DEFAULT_MAX_STAGES,
        max_tasks: int = DEFAULT_MAX_TASKS,
        max_minutes: int = DEFAULT_MAX_MINUTES,
        max_criteria: int = DEFAULT_MAX_CRITERIA,
        max_calls: int = DEFAULT_MAX_CALLS,
        context_version: str = PLANNING_CONTEXT_VERSION,
    ) -> None:
        self._provider = provider
        self._max_stages = max_stages
        self._max_tasks = max_tasks
        self._max_minutes = max_minutes
        self._max_criteria = max_criteria
        self._max_calls = max_calls
        self._context_version = context_version
        self._call_count = 0

    @property
    def call_count(self) -> int:
        return self._call_count

    async def create_plan(
        self,
        request: CreatePlanRequest,
        context: WorkflowContext | None,
    ) -> ProjectPlan:
        goal = request.goal.goal
        constraints = request.goal.constraints.model_dump() if request.goal.constraints else None
        calls = 0

        # Stage 1: Safety guard
        decision = await run_safety_guard(goal, self._provider)
        if decision.verdict in ("unsupported", "unsafe"):
            raise SafetyRejectionError(decision.reason, code=decision.code)
        # needs_safe_reframing and allowed proceed
        if decision.verdict != "allowed":
            pass  # reframing proceeds with the original goal for now

        # Stage 2: Normalize
        normalized = await run_normalizer(goal, constraints, self._provider)
        calls += 1

        # Stage 3: Plan
        planner_output = await run_planner(
            normalized, constraints,
            self._max_stages, self._max_tasks, self._max_minutes, self._max_criteria,
            self._provider,
        )
        calls += 1

        # Stage 4: Critique
        critic_output = await run_critic(goal, planner_output.draft, self._provider)
        calls += 1

        # Stage 5: Finalize
        final_output = await run_finalizer(goal, planner_output.draft, critic_output, self._provider)
        calls += 1
        self._call_count = calls

        if calls > self._max_calls:
            raise PlanningError(
                code="CALL_BUDGET_EXCEEDED",
                message=f"Planning used {calls} calls, exceeding budget of {self._max_calls}",
                stage="workflow",
            )

        # Stage 6: Assemble (deterministic, no AI call)
        plan = assemble_project_plan(normalized, final_output.draft, goal)
        return plan
