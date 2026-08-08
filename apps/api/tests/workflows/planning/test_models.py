"""Tests for internal planning models."""

import pytest
from pydantic import ValidationError

from src.schemas.plan import EvaluationRubric, RubricDimension, SubmissionType
from src.workflows.planning.models import (
    CriticOutput,
    DraftPlan,
    DraftStage,
    DraftTask,
    NormalizedGoalOutput,
    SafetyDecision,
)


def _make_rubric() -> EvaluationRubric:
    return EvaluationRubric(
        dimensions=[RubricDimension(criterion="C", weight=1.0, description="D")],
        pass_score=0.7,
    )


class TestDraftTask:
    def test_valid_task(self) -> None:
        t = DraftTask(
            ref="t1", stage_ref="s1", title="Test", objective="Do it",
            estimated_minutes=30, acceptance_criteria=["Done"],
            submission_type=SubmissionType.TEXT, rubric=_make_rubric(),
        )
        assert t.ref == "t1"

    def test_extra_fields_rejected(self) -> None:
        with pytest.raises(ValidationError):
            DraftTask(
                ref="t1", stage_ref="s1", title="T", objective="O",
                estimated_minutes=30, acceptance_criteria=["A"],
                submission_type=SubmissionType.TEXT, rubric=_make_rubric(),
                unknown_field=True,
            )

    def test_empty_ref_rejected(self) -> None:
        with pytest.raises(ValidationError):
            DraftTask(
                ref="", stage_ref="s1", title="T", objective="O",
                estimated_minutes=30, acceptance_criteria=["A"],
                submission_type=SubmissionType.TEXT, rubric=_make_rubric(),
            )


class TestDraftPlan:
    def test_valid_plan(self) -> None:
        plan = DraftPlan(
            definition_of_done="All tasks done",
            stages=[DraftStage(ref="s1", title="Stage 1")],
            tasks=[
                DraftTask(
                    ref="t1", stage_ref="s1", title="T1", objective="Do it",
                    estimated_minutes=30, acceptance_criteria=["Done"],
                    submission_type=SubmissionType.TEXT, rubric=_make_rubric(),
                ),
            ],
        )
        assert len(plan.tasks) == 1

    def test_empty_stages_rejected(self) -> None:
        with pytest.raises(ValidationError):
            DraftPlan(definition_of_done="Done", stages=[], tasks=[])


class TestSafetyDecision:
    def test_valid_decision(self) -> None:
        d = SafetyDecision(verdict="allowed", code="OK")
        assert d.verdict == "allowed"


class TestNormalizedGoalOutput:
    def test_valid_output(self) -> None:
        from src.schemas.plan import GoalCategory
        ng = NormalizedGoalOutput(
            title="Learn Rust", normalized_goal="Learn Rust programming",
            category=GoalCategory.PROGRAMMING,
            definition_of_done_candidates=["Build a CLI tool"],
        )
        assert ng.category == GoalCategory.PROGRAMMING


class TestCriticOutput:
    def test_valid_output(self) -> None:
        from src.workflows.planning.models import CriticFinding
        c = CriticOutput(findings=[
            CriticFinding(code="goal_mismatch", severity="warning", description="Test"),
        ])
        assert len(c.findings) == 1
