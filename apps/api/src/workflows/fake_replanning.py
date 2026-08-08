"""Deterministic fake replanning workflow — never performs network I/O."""

from __future__ import annotations

from datetime import UTC, datetime

from ..schemas.replan import (
    DependencyChange,
    ReplanProposal,
    ReplanRequest,
    ReplanResponse,
    TaskAddition,
    TaskModification,
    TaskRemoval,
    TaskRetainedSummary,
)


class FakeReplanningWorkflow:
    """Deterministic fake replanner with configurable scenarios."""

    def __init__(self) -> None:
        self.call_count = 0
        self._scenario: str = "add_task"

    def set_scenario(self, scenario: str) -> None:
        """Set scenario: add_task, remove_task, modify_task, invalid_modify_passed, invalid_cycle, invalid_no_entry."""
        self._scenario = scenario

    async def propose_replan(
        self,
        request: ReplanRequest,
        context: object | None,
    ) -> ReplanResponse:
        self.call_count += 1
        scenario = self._scenario

        if scenario == "add_task":
            return self._make_add_task(request.plan_id)
        elif scenario == "remove_task":
            return self._make_remove_task(request.plan_id)
        elif scenario == "modify_task":
            return self._make_modify_task(request.plan_id)
        elif scenario == "invalid_modify_passed":
            return self._make_invalid_modify_passed(request.plan_id)
        elif scenario == "invalid_cycle":
            return self._make_invalid_cycle(request.plan_id)
        elif scenario == "invalid_no_entry":
            return self._make_invalid_no_entry(request.plan_id)
        else:
            return self._make_add_task(request.plan_id)

    def _make_add_task(self, plan_id: str) -> ReplanResponse:
        return ReplanResponse(
            plan_id=plan_id,
            proposal=ReplanProposal(
                retained_tasks=[
                    TaskRetainedSummary(task_id="task_1", title="Task 1", status="passed", passed=True),
                ],
                added_tasks=[
                    TaskAddition(
                        task_id="task_7",
                        title="Additional polish and review",
                        stage_id="stage_3",
                        dependencies=["task_6"],
                        reason="Extra quality assurance step",
                    ),
                ],
                dependency_changes=[
                    DependencyChange(task_id="task_7", added_dependencies=["task_6"]),
                ],
                summary="Added one extra task for quality assurance.",
            ),
            created_at=datetime.now(UTC),
        )

    def _make_remove_task(self, plan_id: str) -> ReplanResponse:
        return ReplanResponse(
            plan_id=plan_id,
            proposal=ReplanProposal(
                retained_tasks=[
                    TaskRetainedSummary(task_id="task_1", title="Task 1", status="passed", passed=True),
                ],
                removed_tasks=[
                    TaskRemoval(task_id="task_6", title="Documentation and final polish", reason="Deemed unnecessary"),
                ],
                summary="Removed one future task.",
            ),
            created_at=datetime.now(UTC),
        )

    def _make_modify_task(self, plan_id: str) -> ReplanResponse:
        return ReplanResponse(
            plan_id=plan_id,
            proposal=ReplanProposal(
                retained_tasks=[
                    TaskRetainedSummary(task_id="task_1", title="Task 1", status="passed", passed=True),
                ],
                modified_tasks=[
                    TaskModification(
                        task_id="task_5",
                        original_title="Code review and refactor",
                        new_title="Simplified code review",
                        changes_summary="Reduced scope for easier completion",
                    ),
                ],
                summary="Simplified one future task.",
            ),
            created_at=datetime.now(UTC),
        )

    def _make_invalid_modify_passed(self, plan_id: str) -> ReplanResponse:
        return ReplanResponse(
            plan_id=plan_id,
            proposal=ReplanProposal(
                retained_tasks=[
                    TaskRetainedSummary(task_id="task_1", title="Task 1", status="passed", passed=True),
                ],
                modified_tasks=[
                    TaskModification(
                        task_id="task_1",
                        original_title="Task 1",
                        new_title="Changed",
                        changes_summary="Should be rejected",
                    ),
                ],
                summary="Attempts to modify a passed task — should be invalid.",
            ),
            created_at=datetime.now(UTC),
        )

    def _make_invalid_cycle(self, plan_id: str) -> ReplanResponse:
        return ReplanResponse(
            plan_id=plan_id,
            proposal=ReplanProposal(
                retained_tasks=[],
                added_tasks=[
                    TaskAddition(task_id="task_a", title="A", stage_id="stage_1", dependencies=["task_b"], reason="Test"),
                    TaskAddition(task_id="task_b", title="B", stage_id="stage_1", dependencies=["task_a"], reason="Test"),
                ],
                summary="Creates a dependency cycle — should be invalid.",
            ),
            created_at=datetime.now(UTC),
        )

    def _make_invalid_no_entry(self, plan_id: str) -> ReplanResponse:
        return ReplanResponse(
            plan_id=plan_id,
            proposal=ReplanProposal(
                retained_tasks=[],
                removed_tasks=[TaskRemoval(task_id="task_1", title="Task 1", reason="Test")],
                added_tasks=[],
                modified_tasks=[],
                summary="No tasks with zero deps — should be invalid.",
            ),
            created_at=datetime.now(UTC),
        )
