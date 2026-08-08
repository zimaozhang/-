"""Replanning models — domain-level plan changes without executable patches."""

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from .common import SourceCitation


class ReplanReason(StrEnum):
    """Reason for requesting a replan."""

    TASK_FAILED_REPEATEDLY = "task_failed_repeatedly"
    USER_REQUESTED = "user_requested"
    GOAL_CHANGED = "goal_changed"
    CONSTRAINT_CHANGED = "constraint_changed"
    SCOPE_CHANGED = "scope_changed"


# ── Replan request ───────────────────────────────────────────


class ReplanRequest(BaseModel):
    """Request to regenerate affected future tasks."""

    plan_id: str = Field(min_length=1, description="Plan to replan", examples=["plan_abc123"])
    reason: ReplanReason = Field(description="Why replanning was triggered")
    description: str = Field(
        default="",
        max_length=2000,
        description="User-provided context for the replan",
    )
    preserve_task_ids: list[str] = Field(
        default_factory=list,
        description="Task IDs that must be preserved unchanged",
    )

    model_config = {"extra": "forbid"}


# ── Task retention ───────────────────────────────────────────


class TaskRetainedSummary(BaseModel):
    """Summary of a task that was preserved during replanning."""

    task_id: str = Field(description="Preserved task ID")
    title: str = Field(description="Task title")
    status: str = Field(description="Task status at time of replan")
    passed: bool = Field(description="Whether the task had passed")


# ── Plan changes ─────────────────────────────────────────────


class TaskModification(BaseModel):
    """A modified task in the replan."""

    task_id: str = Field(description="ID of the modified task")
    original_title: str = Field(description="Original task title")
    new_title: str = Field(description="New task title")
    changes_summary: str = Field(description="Summary of what changed and why")


class TaskAddition(BaseModel):
    """A new task added during replan."""

    task_id: str = Field(description="ID of the new task")
    title: str = Field(description="New task title")
    stage_id: str = Field(description="Stage the task belongs to")
    dependencies: list[str] = Field(default_factory=list, description="Task dependencies")
    reason: str = Field(description="Why this task was added")


class TaskRemoval(BaseModel):
    """A task removed during replan."""

    task_id: str = Field(description="ID of the removed task")
    title: str = Field(description="Title of the removed task")
    reason: str = Field(description="Why this task was removed")


class DependencyChange(BaseModel):
    """A dependency change during replan."""

    task_id: str = Field(description="Task whose dependencies changed")
    added_dependencies: list[str] = Field(default_factory=list, description="New dependencies added")
    removed_dependencies: list[str] = Field(default_factory=list, description="Dependencies removed")


# ── Replan proposal ──────────────────────────────────────────


class ReplanProposal(BaseModel):
    """Proposed plan changes for user review."""

    retained_tasks: list[TaskRetainedSummary] = Field(description="Tasks preserved unchanged")
    modified_tasks: list[TaskModification] = Field(default_factory=list, description="Modified tasks")
    added_tasks: list[TaskAddition] = Field(default_factory=list, description="New tasks")
    removed_tasks: list[TaskRemoval] = Field(default_factory=list, description="Removed tasks")
    dependency_changes: list[DependencyChange] = Field(default_factory=list, description="Dependency changes")
    summary: str = Field(description="Human-readable summary of all changes")
    citations: list[SourceCitation] = Field(
        default_factory=list,
        description="Knowledge sources cited in the new plan",
    )


# ── Replan response ──────────────────────────────────────────


class ReplanResponse(BaseModel):
    """Response containing a replan proposal."""

    plan_id: str = Field(description="Plan that was replanned")
    proposal: ReplanProposal = Field(description="Proposed changes for user review")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
