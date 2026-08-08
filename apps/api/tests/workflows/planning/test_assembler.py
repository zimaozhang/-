"""Tests for deterministic plan assembler."""

from datetime import UTC, datetime

import pytest

from src.schemas.plan import EvaluationRubric, GoalCategory, RubricDimension, SubmissionType
from src.workflows.planning.assembler import assemble_project_plan
from src.workflows.planning.models import (
    DraftPlan,
    DraftStage,
    DraftTask,
    NormalizedGoalOutput,
)


def _make_rubric() -> EvaluationRubric:
    return EvaluationRubric(
        dimensions=[RubricDimension(criterion="C", weight=1.0, description="D")],
        pass_score=0.7,
    )


@pytest.fixture
def normalized() -> NormalizedGoalOutput:
    return NormalizedGoalOutput(
        title="Learn Rust", normalized_goal="Learn Rust programming",
        category=GoalCategory.PROGRAMMING,
        definition_of_done_candidates=["Build a CLI tool"],
        scope_boundaries="Rust basics + one CLI project",
    )


@pytest.fixture
def draft() -> DraftPlan:
    return DraftPlan(
        definition_of_done="Working CLI tool with tests",
        stages=[
            DraftStage(ref="s1", title="Setup", description="Get ready"),
            DraftStage(ref="s2", title="Build", description="Implement"),
        ],
        tasks=[
            DraftTask(ref="t1", stage_ref="s1", title="Install Rust", objective="Install toolchain",
                      estimated_minutes=20, acceptance_criteria=["rustc --version works"],
                      submission_type=SubmissionType.CHECKLIST, rubric=_make_rubric()),
            DraftTask(ref="t2", stage_ref="s1", title="Learn basics", objective="Read chapters 1-4",
                      estimated_minutes=120, dependency_refs=["t1"],
                      acceptance_criteria=["Can explain ownership"], submission_type=SubmissionType.TEXT,
                      rubric=_make_rubric()),
            DraftTask(ref="t3", stage_ref="s2", title="Build CLI", objective="Implement the tool",
                      estimated_minutes=180, dependency_refs=["t2"],
                      acceptance_criteria=["CLI works"], submission_type=SubmissionType.CODE,
                      rubric=_make_rubric()),
        ],
    )


class TestAssembleProjectPlan:
    def test_produces_valid_plan(self, normalized, draft) -> None:
        plan = assemble_project_plan(normalized, draft, "Learn Rust")
        assert len(plan.stages) == 2
        assert len(plan.tasks) == 3
        # First task should be available (no dependencies)
        assert plan.tasks[0].status.value == "available"
        # Tasks with dependencies should be locked
        assert plan.tasks[1].status.value == "locked"

    def test_deterministic_ids_with_factory(self, normalized, draft) -> None:
        counter = [0]

        def seq_id(prefix: str) -> str:
            counter[0] += 1
            return f"{prefix}_{counter[0]}"

        plan1 = assemble_project_plan(normalized, draft, "Learn Rust", id_factory=seq_id)
        counter[0] = 0  # Reset
        plan2 = assemble_project_plan(normalized, draft, "Learn Rust", id_factory=seq_id)
        assert plan1.stages[0].id == plan2.stages[0].id
        assert plan1.tasks[0].id == plan2.tasks[0].id

    def test_injectable_timestamps(self, normalized, draft) -> None:
        ts = datetime(2026, 1, 1, tzinfo=UTC)
        plan = assemble_project_plan(normalized, draft, "Learn Rust", now=ts)
        assert plan.created_at == ts
        assert plan.updated_at == ts

    def test_empty_tasks_creates_valid_plan(self, normalized) -> None:
        d = DraftPlan(
            definition_of_done="Done",
            stages=[DraftStage(ref="s1", title="S1")],
            tasks=[
                DraftTask(ref="t1", stage_ref="s1", title="T1", objective="Do it",
                          estimated_minutes=30, acceptance_criteria=["A"],
                          submission_type=SubmissionType.TEXT, rubric=_make_rubric()),
            ],
        )
        plan = assemble_project_plan(normalized, d, "Test")
        assert len(plan.tasks) == 1
        assert plan.tasks[0].status.value == "available"

    def test_dependency_resolution(self, normalized) -> None:
        d = DraftPlan(
            definition_of_done="Done",
            stages=[DraftStage(ref="s1", title="S1")],
            tasks=[
                DraftTask(ref="t1", stage_ref="s1", title="T1", objective="First",
                          estimated_minutes=30, acceptance_criteria=["A"],
                          submission_type=SubmissionType.TEXT, rubric=_make_rubric()),
                DraftTask(ref="t2", stage_ref="s1", title="T2", objective="Second",
                          estimated_minutes=30, dependency_refs=["t1"],
                          acceptance_criteria=["B"], submission_type=SubmissionType.TEXT,
                          rubric=_make_rubric()),
            ],
        )
        plan = assemble_project_plan(normalized, d, "Test")
        assert plan.tasks[0].status.value == "available"
        assert plan.tasks[1].status.value == "locked"
        # Task 2 depends on task 1
        resolved_task2 = plan.tasks[1]
        resolved_task1 = plan.tasks[0]
        assert resolved_task1.id in resolved_task2.dependencies
