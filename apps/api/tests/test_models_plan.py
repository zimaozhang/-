"""Tests for plan and goal models."""

import pytest
from pydantic import ValidationError

from src.schemas.plan import (
    CreatePlanRequest,
    DefinitionOfDone,
    EvaluationRubric,
    GoalCategory,
    GoalIntakeRequest,
    NormalizedGoal,
    ProjectPlan,
    RubricDimension,
    Stage,
    SubmissionType,
    TaskNode,
)


def _make_rubric(pass_score: float = 0.7) -> EvaluationRubric:
    return EvaluationRubric(
        dimensions=[
            RubricDimension(criterion="C1", weight=0.5, description="D1"),
            RubricDimension(criterion="C2", weight=0.5, description="D2"),
        ],
        pass_score=pass_score,
    )


def _make_task(
    id_: str,
    stage_id: str = "stage_1",
    dependencies: list[str] | None = None,
    submission_type: SubmissionType = SubmissionType.TEXT,
    rubric: EvaluationRubric | None = None,
) -> TaskNode:
    return TaskNode(
        id=id_,
        stage_id=stage_id,
        title=f"Task {id_}",
        description="Description",
        dependencies=dependencies or [],
        estimated_effort_minutes=30,
        submission_type=submission_type,
        acceptance_criteria=["Complete it"],
        evaluation_rubric=rubric or _make_rubric(),
    )


def _make_stage(id_: str, order: int) -> Stage:
    return Stage(id=id_, title=f"Stage {id_}", order=order)


class TestGoalIntakeRequest:
    def test_minimal_goal(self) -> None:
        req = GoalIntakeRequest(goal="Learn Rust")
        assert req.goal == "Learn Rust"
        assert req.category is None

    def test_full_request(self) -> None:
        from src.schemas.plan import GoalConstraints

        req = GoalIntakeRequest(
            goal="Learn Rust",
            category=GoalCategory.PROGRAMMING,
            constraints=GoalConstraints(experience_level="beginner"),
        )
        assert req.category == GoalCategory.PROGRAMMING
        assert req.constraints is not None
        assert req.constraints.experience_level == "beginner"

    def test_rejects_empty_goal(self) -> None:
        with pytest.raises(ValidationError):
            GoalIntakeRequest(goal="")

    def test_rejects_goal_too_long(self) -> None:
        with pytest.raises(ValidationError):
            GoalIntakeRequest(goal="x" * 5001)


class TestNormalizedGoal:
    def test_valid(self) -> None:
        ng = NormalizedGoal(
            original="Learn rust",
            normalized="Learn the Rust programming language fundamentals",
            category=GoalCategory.PROGRAMMING,
        )
        assert ng.category == GoalCategory.PROGRAMMING
        assert ng.detected_unsupported is False

    def test_unsupported_goal(self) -> None:
        ng = NormalizedGoal(
            original="Diagnose my illness",
            normalized="Diagnose my illness",
            category=GoalCategory.LEARNING,
            detected_unsupported=True,
            unsupported_reason="Medical diagnosis is not supported.",
        )
        assert ng.detected_unsupported is True
        assert ng.unsupported_reason is not None


class TestEvaluationRubric:
    def test_valid_rubric(self) -> None:
        rubric = _make_rubric()
        assert len(rubric.dimensions) == 2

    def test_weights_must_sum_to_one(self) -> None:
        with pytest.raises(ValidationError) as exc:
            EvaluationRubric(
                dimensions=[
                    RubricDimension(criterion="C1", weight=0.3, description="D1"),
                    RubricDimension(criterion="C2", weight=0.3, description="D2"),
                ],
                pass_score=0.7,
            )
        assert "expected 1.0" in str(exc.value)

    def test_weights_exactly_one(self) -> None:
        rubric = EvaluationRubric(
            dimensions=[
                RubricDimension(criterion="C1", weight=1.0, description="D1"),
            ],
            pass_score=0.8,
        )
        assert len(rubric.dimensions) == 1

    def test_pass_score_out_of_range(self) -> None:
        with pytest.raises(ValidationError) as exc:
            EvaluationRubric(
                dimensions=[
                    RubricDimension(criterion="C1", weight=1.0, description="D1"),
                ],
                pass_score=1.5,
                scoring_range=(0.0, 1.0),
            )
        assert "less_than_equal" in str(exc.value) or "Pass score" in str(exc.value) or "outside" in str(exc.value)

    def test_negative_weight_rejected(self) -> None:
        with pytest.raises(ValidationError):
            RubricDimension(criterion="C1", weight=-0.1, description="D1")

    def test_zero_weight_rejected(self) -> None:
        with pytest.raises(ValidationError):
            RubricDimension(criterion="C1", weight=0.0, description="D1")


class TestProjectPlan:
    def test_valid_plan(self) -> None:
        plan = ProjectPlan(
            id="plan_1",
            normalized_goal=NormalizedGoal(
                original="Test",
                normalized="Test",
                category=GoalCategory.GENERAL_PLANNING,
            ),
            definition_of_done=DefinitionOfDone(statement="All tasks done"),
            stages=[_make_stage("stage_1", 0)],
            tasks=[_make_task("task_1"), _make_task("task_2", dependencies=["task_1"])],
        )
        assert plan.id == "plan_1"
        assert len(plan.tasks) == 2
        assert plan.tasks[1].dependencies == ["task_1"]

    def test_duplicate_task_ids_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc:
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement="Done"),
                stages=[_make_stage("stage_1", 0)],
                tasks=[_make_task("task_1"), _make_task("task_1")],
            )
        assert "Duplicate task" in str(exc.value)

    def test_duplicate_stage_ids_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc:
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement="Done"),
                stages=[_make_stage("stage_1", 0), _make_stage("stage_1", 1)],
                tasks=[_make_task("task_1", stage_id="stage_1")],
            )
        assert "Duplicate stage" in str(exc.value)

    def test_missing_stage_reference_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc:
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement="Done"),
                stages=[_make_stage("stage_1", 0)],
                tasks=[_make_task("task_1", stage_id="nonexistent")],
            )
        assert "unknown stage" in str(exc.value).lower()

    def test_missing_dependency_reference_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc:
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement="Done"),
                stages=[_make_stage("stage_1", 0)],
                tasks=[_make_task("task_1", dependencies=["nonexistent"])],
            )
        assert "unknown task" in str(exc.value).lower()

    def test_self_dependency_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc:
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement="Done"),
                stages=[_make_stage("stage_1", 0)],
                tasks=[_make_task("task_1", dependencies=["task_1"])],
            )
        assert "cannot depend on itself" in str(exc.value).lower()

    def test_dependency_cycle_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc:
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement="Done"),
                stages=[_make_stage("stage_1", 0)],
                tasks=[
                    _make_task("task_1", dependencies=["task_3"]),
                    _make_task("task_2", dependencies=["task_1"]),
                    _make_task("task_3", dependencies=["task_2"]),
                ],
            )
        assert "cycle" in str(exc.value).lower()

    def test_no_available_task_rejected(self) -> None:
        """All tasks have dependencies — none is initially available."""
        with pytest.raises(ValidationError) as exc:
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement="Done"),
                stages=[_make_stage("stage_1", 0)],
                tasks=[
                    _make_task("task_1", dependencies=["task_2"]),
                    _make_task("task_2", dependencies=["task_1"]),
                ],
            )
        assert "cycle" in str(exc.value).lower()

    def test_empty_definition_of_done_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement=""),
                stages=[_make_stage("stage_1", 0)],
                tasks=[_make_task("task_1")],
            )

    def test_empty_acceptance_criteria_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TaskNode(
                id="t1",
                stage_id="s1",
                title="Task",
                description="Desc",
                estimated_effort_minutes=30,
                submission_type=SubmissionType.TEXT,
                acceptance_criteria=[],
                evaluation_rubric=_make_rubric(),
            )

    def test_effort_over_max_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TaskNode(
                id="t1",
                stage_id="s1",
                title="Task",
                description="Desc",
                estimated_effort_minutes=500,
                submission_type=SubmissionType.TEXT,
                acceptance_criteria=["Do it"],
                evaluation_rubric=_make_rubric(),
            )

    def test_effort_zero_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TaskNode(
                id="t1",
                stage_id="s1",
                title="Task",
                description="Desc",
                estimated_effort_minutes=0,
                submission_type=SubmissionType.TEXT,
                acceptance_criteria=["Do it"],
                evaluation_rubric=_make_rubric(),
            )

    def test_duplicate_stage_order_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc:
            ProjectPlan(
                id="plan_1",
                normalized_goal=NormalizedGoal(
                    original="Test", normalized="Test", category=GoalCategory.GENERAL_PLANNING
                ),
                definition_of_done=DefinitionOfDone(statement="Done"),
                stages=[
                    Stage(id="s1", title="S1", order=0),
                    Stage(id="s2", title="S2", order=0),
                ],
                tasks=[_make_task("task_1", stage_id="s1")],
            )
        assert "Duplicate stage order" in str(exc.value)


class TestCreatePlanRequest:
    def test_extra_fields_rejected(self) -> None:
        with pytest.raises(ValidationError):
            CreatePlanRequest(
                goal=GoalIntakeRequest(goal="Test"),
                unknown_field="should_reject_this",
            )

    def test_valid_request(self) -> None:
        req = CreatePlanRequest(goal=GoalIntakeRequest(goal="Learn Rust"))
        assert req.goal.goal == "Learn Rust"
