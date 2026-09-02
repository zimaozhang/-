"""Deterministic plan assembler — converts AI internal models to public ProjectPlan.

The model NEVER controls: statuses, progress, timestamps, attempt history,
audit history, job IDs, or completion decisions.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import uuid4

from ...domain.state_machine import recompute_availability, validate_project_state
from ...schemas.plan import (
    DefinitionOfDone,
    NormalizedGoal,
    ProductSpec,
    ProjectPlan,
    ProjectStatus,
    Stage,
    TaskNode,
    TaskStatus,
)
from .errors import PlanningError
from .models import DraftPlan, NormalizedGoalOutput

# Default ID factory for production — can be overridden in tests
_DEFAULT_ID = lambda prefix: f"{prefix}_{uuid4().hex[:8]}"


def assemble_project_plan(
    normalized: NormalizedGoalOutput,
    final_draft: DraftPlan,
    original_goal: str,
    *,
    now: datetime | None = None,
    id_factory: Callable[[str], str] | None = None,
    product_spec: ProductSpec | None = None,
) -> ProjectPlan:
    """Convert validated internal models into a public ProjectPlan.

    Args:
        normalized: Output from the goal normalizer
        final_draft: Corrected plan from the finalizer
        original_goal: User's original goal text
        now: Injectable clock for tests
        id_factory: Injectable ID generator for tests (default: uuid-based)
        product_spec: Optional product/technical spec (vibe coding)

    Returns:
        A fully validated public ProjectPlan

    Raises:
        PlanningError: If assembly fails validation
    """
    ts = now or datetime.now(UTC)
    make_id = id_factory or _DEFAULT_ID

    plan_id = make_id("plan")

    # ── Build public stages ───────────────────────────────────
    stage_id_map: dict[str, str] = {}
    public_stages: list[Stage] = []
    for i, ds in enumerate(final_draft.stages):
        sid = make_id("stage")
        stage_id_map[ds.ref] = sid
        public_stages.append(
            Stage(id=sid, title=ds.title, description=ds.description, order=i)
        )

    # ── Build public tasks ────────────────────────────────────
    task_id_map: dict[str, str] = {}
    public_tasks: list[TaskNode] = []

    for dt in final_draft.tasks:
        tid = make_id("task")
        task_id_map[dt.ref] = tid

        resolved_deps = [task_id_map[d] for d in dt.dependency_refs if d in task_id_map]
        resolved_stage = stage_id_map.get(dt.stage_ref, public_stages[0].id)

        task = TaskNode(
            id=tid,
            stage_id=resolved_stage,
            title=dt.title,
            description=dt.objective,
            dependencies=resolved_deps,
            estimated_effort_minutes=dt.estimated_minutes,
            submission_type=dt.submission_type,
            acceptance_criteria=dt.acceptance_criteria,
            evaluation_rubric=dt.rubric,
            status=TaskStatus.LOCKED,
        )
        public_tasks.append(task)

    # ── Build public plan ─────────────────────────────────────
    plan = ProjectPlan(
        id=plan_id,
        normalized_goal=NormalizedGoal(
            original=original_goal,
            normalized=normalized.normalized_goal,
            category=normalized.category,
        ),
        definition_of_done=DefinitionOfDone(
            statement=final_draft.definition_of_done,
        ),
        stages=public_stages,
        tasks=public_tasks,
        created_at=ts,
        updated_at=ts,
        status=ProjectStatus.DRAFT,
        product_spec=product_spec,
    )

    # ── Apply domain rules ────────────────────────────────────
    plan = recompute_availability(plan, now=ts)
    from ...domain.progress import derive_project_status
    plan.status = derive_project_status(plan)

    # ── Final validation ──────────────────────────────────────
    issues = validate_project_state(plan)
    if issues:
        raise PlanningError(
            code="INVALID_ASSEMBLED_PLAN",
            message=f"Assembled plan failed validation: {'; '.join(issues)}",
            stage="assembler",
        )

    return plan
