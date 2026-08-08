"""Replan proposal validation and application — pure domain rules."""

from __future__ import annotations

import copy
from datetime import UTC, datetime

from ..schemas.plan import ProjectPlan, TaskStatus
from ..schemas.replan import ReplanProposal
from .errors import InvalidReplanProposalError


def validate_replan_proposal(project: ProjectPlan, proposal: ReplanProposal) -> list[str]:
    """Validate a replan proposal against a project. Returns list of issues.

    Empty list means the proposal is valid.
    """
    issues: list[str] = []
    task_map = {t.id: t for t in project.tasks}
    passed_ids = {t.id for t in project.tasks if t.status == TaskStatus.PASSED}

    # 1. Cannot modify passed tasks
    for retained in proposal.retained_tasks:
        if retained.task_id in passed_ids and not retained.passed:
            issues.append(f"Retained task '{retained.task_id}' was passed but not marked as passed")
    for mod in proposal.modified_tasks:
        if mod.task_id in passed_ids:
            issues.append(f"Cannot modify passed task '{mod.task_id}'")
    for rem in proposal.removed_tasks:
        if rem.task_id in passed_ids:
            issues.append(f"Cannot remove passed task '{rem.task_id}'")

    # 2. No duplicate IDs
    new_ids: set[str] = set()
    for added in proposal.added_tasks:
        if added.task_id in task_map:
            issues.append(f"Added task '{added.task_id}' duplicates existing task ID")
        if added.task_id in new_ids:
            issues.append(f"Duplicate new task ID '{added.task_id}'")
        new_ids.add(added.task_id)

    # 3. Build proposed task graph and check for cycles
    proposed_graph = _build_proposed_graph(project, proposal)
    cycle_issues = _check_cycles(proposed_graph)
    issues.extend(cycle_issues)

    # 4. Missing dependency references
    all_ids = set(proposed_graph.keys())
    for tid, deps in proposed_graph.items():
        for dep_id in deps:
            if dep_id not in all_ids:
                issues.append(f"Task '{tid}' depends on unknown task '{dep_id}'")

    # 5. Must have at least one task with no dependencies (entry point)
    has_entry = any(not deps for deps in proposed_graph.values())
    if not has_entry:
        issues.append("Proposal leaves no task without dependencies")

    return issues


def apply_replan_proposal(
    project: ProjectPlan,
    proposal: ReplanProposal,
    now: datetime | None = None,
) -> ProjectPlan:
    """Apply a validated replan proposal to a project.

    The proposal must have been validated first. This function:
    - Preserves passed tasks unchanged
    - Removes tasks listed for removal
    - Modifies tasks listed for modification
    - Adds new tasks
    - Updates dependencies
    - Recomputes availability and status
    """
    proj = copy.deepcopy(project)
    ts = now or datetime.now(UTC)
    task_map = {t.id: t for t in proj.tasks}
    stage_ids = {s.id for s in proj.stages}

    # Remove tasks
    remove_ids = {r.task_id for r in proposal.removed_tasks}
    proj.tasks = [t for t in proj.tasks if t.id not in remove_ids]

    # Modify tasks
    for mod in proposal.modified_tasks:
        if mod.task_id in task_map:
            t = task_map[mod.task_id]
            t.title = mod.new_title
            t.status = TaskStatus.LOCKED  # will be recomputed

    # Add tasks
    for added in proposal.added_tasks:
        if added.stage_id not in stage_ids:
            raise InvalidReplanProposalError(
                f"Added task '{added.task_id}' references unknown stage '{added.stage_id}'"
            )
        from ..schemas.plan import EvaluationRubric, RubricDimension, SubmissionType
        from ..schemas.plan import TaskNode as TaskNodeCls

        default_rubric = EvaluationRubric(
            dimensions=[
                RubricDimension(criterion="Completeness", weight=1.0, description="Task completed as specified"),
            ],
            pass_score=0.7,
        )
        new_t = TaskNodeCls(
            id=added.task_id,
            stage_id=added.stage_id,
            title=added.title,
            description=added.reason,
            dependencies=added.dependencies,
            estimated_effort_minutes=30,
            submission_type=SubmissionType.TEXT,
            acceptance_criteria=["Complete as described"],
            evaluation_rubric=default_rubric,
            status=TaskStatus.LOCKED,
        )
        proj.tasks.append(new_t)

    # Apply dependency changes
    for dc in proposal.dependency_changes:
        if dc.task_id in task_map:
            t = task_map[dc.task_id]
            current = set(t.dependencies)
            current.difference_update(dc.removed_dependencies)
            current.update(dc.added_dependencies)
            t.dependencies = sorted(current)

    # Recompute availability
    from .state_machine import recompute_availability

    proj = recompute_availability(proj, now=ts)
    proj.updated_at = ts

    # Record audit event
    audit = {
        "type": "replan_applied",
        "timestamp": ts.isoformat(),
        "summary": proposal.summary,
    }
    if not hasattr(proj, "_audit_log"):
        proj.__dict__["_audit_log"] = []
    proj.__dict__["_audit_log"].append(audit)

    return proj


def _build_proposed_graph(
    project: ProjectPlan,
    proposal: ReplanProposal,
) -> dict[str, set[str]]:
    """Build the proposed dependency graph after applying the proposal."""
    graph: dict[str, set[str]] = {t.id: set(t.dependencies) for t in project.tasks}

    # Remove tasks
    for rem in proposal.removed_tasks:
        graph.pop(rem.task_id, None)
        for deps in graph.values():
            deps.discard(rem.task_id)

    # Modify tasks (dependencies may change)
    for mod in proposal.modified_tasks:
        if mod.task_id in graph:
            # Keep existing deps; dependency_changes handled separately
            pass

    # Add tasks
    for added in proposal.added_tasks:
        graph[added.task_id] = set(added.dependencies)

    # Dependency changes
    for dc in proposal.dependency_changes:
        if dc.task_id in graph:
            graph[dc.task_id].difference_update(dc.removed_dependencies)
            graph[dc.task_id].update(dc.added_dependencies)

    return graph


def _check_cycles(graph: dict[str, set[str]]) -> list[str]:
    """Kahn's algorithm. Returns issue descriptions if cycles found."""
    all_ids = set(graph.keys())
    in_degree = {tid: len(deps) for tid, deps in graph.items()}
    queue = [tid for tid, deg in in_degree.items() if deg == 0]
    visited = 0

    while queue:
        node = queue.pop()
        visited += 1
        for tid in all_ids:
            if node in graph.get(tid, set()):
                in_degree[tid] -= 1
                if in_degree[tid] == 0:
                    queue.append(tid)

    if visited != len(graph):
        remaining = [tid for tid, deg in in_degree.items() if deg > 0]
        return [f"Dependency cycle detected involving: {remaining}"]
    return []
