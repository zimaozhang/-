"""Tests for replanning models."""

import pytest
from pydantic import ValidationError

from src.schemas.replan import (
    DependencyChange,
    ReplanProposal,
    ReplanReason,
    ReplanRequest,
    ReplanResponse,
    TaskAddition,
    TaskModification,
    TaskRemoval,
    TaskRetainedSummary,
)


class TestReplanRequest:
    def test_valid(self) -> None:
        req = ReplanRequest(
            plan_id="plan_1",
            reason=ReplanReason.USER_REQUESTED,
            description="Change scope",
            preserve_task_ids=["task_1", "task_2"],
        )
        assert req.plan_id == "plan_1"
        assert req.reason == ReplanReason.USER_REQUESTED
        assert len(req.preserve_task_ids) == 2

    def test_extra_fields_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ReplanRequest(
                plan_id="plan_1",
                reason=ReplanReason.USER_REQUESTED,
                extra=True,
            )

    def test_empty_plan_id_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ReplanRequest(plan_id="", reason=ReplanReason.USER_REQUESTED)


class TestReplanProposal:
    def test_minimal_proposal(self) -> None:
        proposal = ReplanProposal(
            retained_tasks=[
                TaskRetainedSummary(
                    task_id="task_1",
                    title="Install Rust",
                    status="passed",
                    passed=True,
                )
            ],
            summary="Preserved task_1, no changes needed.",
        )
        assert len(proposal.retained_tasks) == 1
        assert proposal.retained_tasks[0].passed is True

    def test_full_proposal(self) -> None:
        proposal = ReplanProposal(
            retained_tasks=[
                TaskRetainedSummary(
                    task_id="task_1", title="Task 1", status="passed", passed=True
                )
            ],
            modified_tasks=[
                TaskModification(
                    task_id="task_2",
                    original_title="Old title",
                    new_title="New title",
                    changes_summary="Updated scope",
                )
            ],
            added_tasks=[
                TaskAddition(
                    task_id="task_3",
                    title="New task",
                    stage_id="stage_2",
                    dependencies=["task_2"],
                    reason="Needed for completion",
                )
            ],
            removed_tasks=[
                TaskRemoval(
                    task_id="task_old",
                    title="Obsolete task",
                    reason="No longer needed",
                )
            ],
            dependency_changes=[
                DependencyChange(
                    task_id="task_3",
                    added_dependencies=["task_1"],
                )
            ],
            summary="Significant replan: added 1, removed 1, modified 1.",
        )
        assert len(proposal.added_tasks) == 1
        assert len(proposal.removed_tasks) == 1
        assert len(proposal.modified_tasks) == 1
        assert len(proposal.dependency_changes) == 1


class TestReplanResponse:
    def test_response(self) -> None:
        proposal = ReplanProposal(
            retained_tasks=[
                TaskRetainedSummary(
                    task_id="task_1", title="Task 1", status="passed", passed=True
                )
            ],
            summary="No changes.",
        )
        resp = ReplanResponse(plan_id="plan_1", proposal=proposal)
        assert resp.plan_id == "plan_1"
        assert resp.proposal.summary == "No changes."
