"""Project progress and completion — pure domain functions."""

from __future__ import annotations

from ..schemas.plan import ProjectPlan, ProjectStatus, TaskNode, TaskStatus


def compute_progress(project: ProjectPlan) -> dict:
    """Compute progress statistics for a project.

    Returns a dict with counts, percentages, and next-action info.
    """
    tasks = project.tasks
    total = len(tasks)
    passed = sum(1 for t in tasks if t.status == TaskStatus.PASSED)
    skipped = sum(1 for t in tasks if t.status == TaskStatus.SKIPPED)
    available = sum(1 for t in tasks if t.status == TaskStatus.AVAILABLE)
    in_progress = sum(1 for t in tasks if t.status == TaskStatus.IN_PROGRESS)
    submitted = sum(1 for t in tasks if t.status == TaskStatus.SUBMITTED)
    needs_revision = sum(1 for t in tasks if t.status == TaskStatus.REVISE)
    locked = sum(1 for t in tasks if t.status == TaskStatus.LOCKED)

    required_total = total  # all tasks required unless optional field added later
    completed_required = passed + skipped
    percentage = min(100, max(0, round(100 * completed_required / max(1, required_total))))

    current = select_current_task(project)

    return {
        "total_tasks": total,
        "passed": passed,
        "skipped": skipped,
        "available": available,
        "in_progress": in_progress,
        "submitted": submitted,
        "needs_revision": needs_revision,
        "locked": locked,
        "required_total": required_total,
        "completed_required": completed_required,
        "completion_percentage": percentage,
        "current_task_id": current.id if current else None,
    }


def derive_project_status(project: ProjectPlan) -> ProjectStatus:
    """Derive the project status from task states."""
    tasks = project.tasks
    if not tasks:
        return ProjectStatus.DRAFT

    all_done = all(t.status in (TaskStatus.PASSED, TaskStatus.SKIPPED) for t in tasks)
    if all_done:
        return ProjectStatus.COMPLETED

    has_actionable = any(
        t.status in (TaskStatus.AVAILABLE, TaskStatus.IN_PROGRESS, TaskStatus.SUBMITTED, TaskStatus.REVISE)
        for t in tasks
    )

    if not has_actionable:
        return ProjectStatus.IN_PROGRESS  # blocked but not abandoned

    return ProjectStatus.IN_PROGRESS


def select_current_task(project: ProjectPlan) -> TaskNode | None:
    """Select the best current task deterministically.

    Priority: in_progress > revise > available (by stage order then task ID).
    """
    tasks = project.tasks
    stage_order = {s.id: s.order for s in project.stages}

    def sort_key(t: TaskNode) -> tuple[int, int, str]:
        status_priority = {
            TaskStatus.IN_PROGRESS: 0,
            TaskStatus.REVISE: 1,
            TaskStatus.AVAILABLE: 2,
        }
        return (
            status_priority.get(t.status, 99),
            stage_order.get(t.stage_id, 999),
            t.id,
        )

    actionable = [
        t for t in tasks
        if t.status in (TaskStatus.IN_PROGRESS, TaskStatus.REVISE, TaskStatus.AVAILABLE)
    ]
    if not actionable:
        return None
    actionable.sort(key=sort_key)
    return actionable[0]
