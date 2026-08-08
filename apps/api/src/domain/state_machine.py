"""Pure task and project state machine.

No FastAPI, no DB, no AI provider, no side effects.
Every function returns a validated updated copy.
"""

from __future__ import annotations

import copy
from datetime import UTC, datetime

from ..schemas.evaluation import EvaluationResult, EvaluationVerdict
from ..schemas.plan import ProjectPlan, TaskNode, TaskStatus
from .errors import (
    EvaluationMismatchError,
    InvalidTaskTransitionError,
)

# ── Valid transitions ────────────────────────────────────────

_VALID_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.LOCKED: {TaskStatus.AVAILABLE},
    TaskStatus.AVAILABLE: {TaskStatus.IN_PROGRESS},
    TaskStatus.IN_PROGRESS: {TaskStatus.SUBMITTED},
    TaskStatus.SUBMITTED: {TaskStatus.PASSED, TaskStatus.REVISE},
    TaskStatus.REVISE: {TaskStatus.IN_PROGRESS},
    # Terminal states — no outgoing transitions during ordinary execution
    TaskStatus.PASSED: set(),
    TaskStatus.SKIPPED: set(),
}


def _check_transition(task_id: str, current: TaskStatus, target: TaskStatus) -> None:
    if target not in _VALID_TRANSITIONS.get(current, set()):
        raise InvalidTaskTransitionError(task_id, current.value, target.value)


# ── Task operations ──────────────────────────────────────────


def start_task(project: ProjectPlan, task_id: str, now: datetime | None = None) -> ProjectPlan:
    """Transition task from available → in_progress."""
    proj = copy.deepcopy(project)
    task = _find_task(proj, task_id)
    _check_transition(task_id, task.status, TaskStatus.IN_PROGRESS)
    task.status = TaskStatus.IN_PROGRESS
    proj.updated_at = now or datetime.now(UTC)
    return proj


def submit_task(
    project: ProjectPlan,
    task_id: str,
    _submission: dict | None = None,
    now: datetime | None = None,
) -> ProjectPlan:
    """Transition task from in_progress → submitted."""
    proj = copy.deepcopy(project)
    task = _find_task(proj, task_id)
    _check_transition(task_id, task.status, TaskStatus.SUBMITTED)
    task.status = TaskStatus.SUBMITTED
    proj.updated_at = now or datetime.now(UTC)
    return proj


def apply_evaluation(
    project: ProjectPlan,
    task_id: str,
    evaluation: EvaluationResult,
    now: datetime | None = None,
) -> ProjectPlan:
    """Apply an evaluation result to a submitted task.

    Only transitions from SUBMITTED → PASSED or SUBMITTED → REVISE.
    Validates that the evaluation is consistent before applying.
    """
    from .evaluation import validate_evaluation_consistency

    proj = copy.deepcopy(project)
    task = _find_task(proj, task_id)

    if task.status != TaskStatus.SUBMITTED:
        raise EvaluationMismatchError(
            task_id,
            f"Task is {task.status.value}, expected submitted.",
        )

    validate_evaluation_consistency(task, evaluation, task_id)

    new_status = TaskStatus.PASSED if evaluation.verdict == EvaluationVerdict.PASS else TaskStatus.REVISE
    task.status = new_status
    proj.updated_at = now or datetime.now(UTC)
    return proj


def recompute_availability(project: ProjectPlan, now: datetime | None = None) -> ProjectPlan:
    """Derive task availability from dependency state.

    - A task with all deps passed becomes available (unless already passed/skipped).
    - A task with any unpassed dep remains locked (unless already passed).
    - Passed tasks are never downgraded.
    """
    proj = copy.deepcopy(project)
    passed_ids = {t.id for t in proj.tasks if t.status == TaskStatus.PASSED}

    for task in proj.tasks:
        if task.status in (TaskStatus.PASSED, TaskStatus.SKIPPED):
            continue
        if task.status == TaskStatus.LOCKED:
            if all(dep in passed_ids for dep in task.dependencies):
                task.status = TaskStatus.AVAILABLE
        # Other statuses (available, in_progress, submitted, revise) unchanged

    proj.updated_at = now or datetime.now(UTC)
    return proj


def validate_project_state(project: ProjectPlan) -> list[str]:
    """Run all structural validators and return a list of issue descriptions.

    Returns empty list if the project is valid.
    """
    issues: list[str] = []
    task_map = {t.id: t for t in project.tasks}

    for task in project.tasks:
        # Self-dependency
        if task.id in task.dependencies:
            issues.append(f"Task '{task.id}' depends on itself")
        # Missing dependency
        for dep_id in task.dependencies:
            if dep_id not in task_map:
                issues.append(f"Task '{task.id}' depends on unknown task '{dep_id}'")

    # Check for cycles
    if not issues:
        cycle_issues = _check_cycles(project)
        issues.extend(cycle_issues)

    return issues


# ── Helpers ──────────────────────────────────────────────────


def _find_task(project: ProjectPlan, task_id: str) -> TaskNode:
    for task in project.tasks:
        if task.id == task_id:
            return task
    raise ValueError(f"Task '{task_id}' not found in project")


def _check_cycles(project: ProjectPlan) -> list[str]:
    """Kahn's algorithm for cycle detection."""
    task_ids = {t.id for t in project.tasks}
    deps: dict[str, set[str]] = {t.id: set(t.dependencies) for t in project.tasks}
    in_degree = {tid: len(deps[tid]) for tid in task_ids}
    queue = [tid for tid, deg in in_degree.items() if deg == 0]
    visited = 0

    while queue:
        node = queue.pop()
        visited += 1
        for tid in task_ids:
            if node in deps[tid]:
                in_degree[tid] -= 1
                if in_degree[tid] == 0:
                    queue.append(tid)

    if visited != len(task_ids):
        remaining = [tid for tid, deg in in_degree.items() if deg > 0]
        return [f"Dependency cycle detected involving: {remaining}"]
    return []
