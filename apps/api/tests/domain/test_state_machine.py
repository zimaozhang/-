"""Tests for pure domain state machine."""

import pytest

from src.domain.errors import EvaluationMismatchError, InvalidTaskTransitionError
from src.domain.state_machine import apply_evaluation, recompute_availability, start_task, submit_task
from src.schemas.evaluation import EvaluationDimension, EvaluationResult, EvaluationVerdict
from src.schemas.plan import (
    DefinitionOfDone,
    EvaluationRubric,
    GoalCategory,
    NormalizedGoal,
    ProjectPlan,
    RubricDimension,
    Stage,
    SubmissionType,
    TaskNode,
    TaskStatus,
)


def _make_plan(tasks: list[TaskNode]) -> ProjectPlan:
    return ProjectPlan(
        id="test",
        normalized_goal=NormalizedGoal(original="test", normalized="test", category=GoalCategory.GENERAL_PLANNING),
        definition_of_done=DefinitionOfDone(statement="All done"),
        stages=[Stage(id="s1", title="Main", order=0)],
        tasks=tasks,
    )


def _make_task(tid: str, deps: list[str] | None = None, status: TaskStatus = TaskStatus.LOCKED) -> TaskNode:
    r = EvaluationRubric(dimensions=[RubricDimension(criterion="C", weight=1.0, description="D")], pass_score=0.7)
    return TaskNode(id=tid, stage_id="s1", title=tid, description=tid, dependencies=deps or [], estimated_effort_minutes=30, submission_type=SubmissionType.TEXT, acceptance_criteria=["Done"], evaluation_rubric=r, status=status)


def _make_pass_eval() -> EvaluationResult:
    return EvaluationResult(verdict=EvaluationVerdict.PASS, overall_score=0.85, dimensions=[EvaluationDimension(criterion="C", score=0.85, weight=1.0, feedback="Good")], confidence=0.9, next_action="Continue")


def _make_revise_eval() -> EvaluationResult:
    return EvaluationResult(verdict=EvaluationVerdict.REVISE, overall_score=0.45, dimensions=[EvaluationDimension(criterion="C", score=0.45, weight=1.0, feedback="Needs work")], revision_instructions="Fix issues", confidence=0.9, next_action="Revise and resubmit")


class TestStartTask:
    def test_locked_cannot_start(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.LOCKED)])
        with pytest.raises(InvalidTaskTransitionError):
            start_task(plan, "t1")

    def test_available_can_start(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.AVAILABLE)])
        result = start_task(plan, "t1")
        assert result.tasks[0].status == TaskStatus.IN_PROGRESS

    def test_passed_cannot_start(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.PASSED)])
        with pytest.raises(InvalidTaskTransitionError):
            start_task(plan, "t1")


class TestSubmitTask:
    def test_in_progress_can_submit(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.IN_PROGRESS)])
        result = submit_task(plan, "t1", {"type": "text", "content": "hi"})
        assert result.tasks[0].status == TaskStatus.SUBMITTED

    def test_available_cannot_submit_directly(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.AVAILABLE)])
        with pytest.raises(InvalidTaskTransitionError):
            submit_task(plan, "t1", {"type": "text"})


class TestApplyEvaluation:
    def test_submitted_can_pass(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.SUBMITTED)])
        result = apply_evaluation(plan, "t1", _make_pass_eval())
        assert result.tasks[0].status == TaskStatus.PASSED

    def test_submitted_can_revise(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.SUBMITTED)])
        result = apply_evaluation(plan, "t1", _make_revise_eval())
        assert result.tasks[0].status == TaskStatus.REVISE

    def test_not_submitted_rejected(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.AVAILABLE)])
        with pytest.raises(EvaluationMismatchError):
            apply_evaluation(plan, "t1", _make_pass_eval())

    def test_passed_immutable(self) -> None:
        plan = _make_plan([_make_task("t1", status=TaskStatus.PASSED)])
        with pytest.raises(EvaluationMismatchError):
            apply_evaluation(plan, "t1", _make_pass_eval())


class TestRecomputeAvailability:
    def test_locked_unlocked_when_deps_pass(self) -> None:
        plan = _make_plan([
            _make_task("t1", status=TaskStatus.PASSED),
            _make_task("t2", deps=["t1"], status=TaskStatus.LOCKED),
        ])
        result = recompute_availability(plan)
        assert result.tasks[1].status == TaskStatus.AVAILABLE

    def test_locked_stays_locked_with_unpassed_dep(self) -> None:
        plan = _make_plan([
            _make_task("t1", status=TaskStatus.AVAILABLE),
            _make_task("t2", deps=["t1"], status=TaskStatus.LOCKED),
        ])
        result = recompute_availability(plan)
        assert result.tasks[1].status == TaskStatus.LOCKED

    def test_passed_not_downgraded(self) -> None:
        plan = _make_plan([
            _make_task("t1", status=TaskStatus.PASSED),
            _make_task("t2", deps=["t1"], status=TaskStatus.PASSED),
        ])
        result = recompute_availability(plan)
        assert result.tasks[0].status == TaskStatus.PASSED
        assert result.tasks[1].status == TaskStatus.PASSED
