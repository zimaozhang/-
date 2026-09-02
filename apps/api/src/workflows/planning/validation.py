"""Deterministic draft-plan structural validation.

The internal ``DraftPlan`` / ``DraftTask`` models only validate each task's
own fields (Pydantic). Cross-task invariants — unknown stage/dependency refs,
dependency cycles, and the existence of an entry-point task — are NOT checked
until the public ``ProjectPlan`` is assembled, at which point a bad plan fails
with a cryptic Pydantic ``ValidationError`` after the critic and finalizer
calls have already been spent.

This module checks those invariants on the DRAFT shape (``ref`` /
``stage_ref`` / ``dependency_refs``) so a bad plan fails fast with a typed
``PlanningError`` before assembly.
"""

from __future__ import annotations

from .models import DraftPlan


def validate_draft_structure(draft: DraftPlan) -> list[str]:
    """Return structural issues in the draft. Empty list means valid.

    Checks are deterministic (no AI) and operate on the internal draft shape,
    which uses ``ref`` / ``stage_ref`` / ``dependency_refs`` — NOT the public
    ``id`` / ``stage_id`` / ``dependencies`` shape.
    """
    issues: list[str] = []

    task_refs = {t.ref for t in draft.tasks}
    stage_refs = {s.ref for s in draft.stages}

    # 1. Unknown stage references
    for t in draft.tasks:
        if t.stage_ref not in stage_refs:
            issues.append(f"unknown_stage_ref: task {t.ref} -> stage {t.stage_ref}")

    # 2. Unknown dependency references
    for t in draft.tasks:
        for dep in t.dependency_refs:
            if dep not in task_refs:
                issues.append(f"unknown_dependency_ref: task {t.ref} -> {dep}")

    # 3. Dependency cycle (Kahn's algorithm)
    if _has_cycle(draft.tasks, task_refs):
        issues.append("dependency_cycle")

    # 4. At least one entry-point task (no dependencies)
    if not any(not t.dependency_refs for t in draft.tasks):
        issues.append("no_entry_point")

    # 5. Duplicate task refs — the assembler maps ref -> id in a dict,
    #    so duplicates would silently overwrite and corrupt dependency resolution.
    seen: set[str] = set()
    dupes: set[str] = set()
    for t in draft.tasks:
        if t.ref in seen:
            dupes.add(t.ref)
        seen.add(t.ref)
    if dupes:
        issues.append(f"duplicate_task_refs: {sorted(dupes)}")

    return issues


def _has_cycle(tasks: list, task_refs: set[str]) -> bool:
    """Kahn's algorithm: True if any node is left with non-zero in-degree."""
    deps = {t.ref: set(t.dependency_refs) & task_refs for t in tasks}
    in_degree = {ref: len(deps[ref]) for ref in task_refs}
    queue = [ref for ref, deg in in_degree.items() if deg == 0]
    visited = 0

    while queue:
        node = queue.pop()
        visited += 1
        for ref in task_refs:
            if node in deps[ref]:
                in_degree[ref] -= 1
                if in_degree[ref] == 0:
                    queue.append(ref)

    return visited != len(task_refs)
