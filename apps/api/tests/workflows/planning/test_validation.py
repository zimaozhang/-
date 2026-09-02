"""Tests for deterministic draft-plan structural validation."""

import json

import pytest

from src.ai.fake import FakeAIProvider
from src.schemas.plan import (
    CreatePlanRequest,
    EvaluationRubric,
    GoalCategory,
    GoalIntakeRequest,
    RubricDimension,
    SubmissionType,
)
from src.workflows.planning.errors import PlanningError
from src.workflows.planning.models import DraftPlan, DraftStage, DraftTask
from src.workflows.planning.validation import validate_draft_structure
from src.workflows.planning.workflow import AIPlanningWorkflow


def _make_rubric() -> EvaluationRubric:
    return EvaluationRubric(
        dimensions=[RubricDimension(criterion="C", weight=1.0, description="D")],
        pass_score=0.7,
    )


def _task(ref: str, deps: list[str] | None = None, stage_ref: str = "s1") -> DraftTask:
    return DraftTask(
        ref=ref,
        stage_ref=stage_ref,
        title=f"Task {ref}",
        objective="Do it",
        estimated_minutes=30,
        dependency_refs=deps or [],
        acceptance_criteria=["Done"],
        submission_type=SubmissionType.TEXT,
        rubric=_make_rubric(),
    )


def _draft(*tasks: DraftTask) -> DraftPlan:
    return DraftPlan(
        definition_of_done="Done",
        stages=[DraftStage(ref="s1", title="S1")],
        tasks=list(tasks),
    )


class TestValidateDraftStructure:
    def test_valid_draft_has_no_issues(self) -> None:
        draft = _draft(_task("t1"), _task("t2", deps=["t1"]))
        assert validate_draft_structure(draft) == []

    def test_detects_cycle(self) -> None:
        draft = _draft(_task("t1", deps=["t2"]), _task("t2", deps=["t1"]))
        issues = validate_draft_structure(draft)
        assert "dependency_cycle" in issues

    def test_detects_unknown_dependency_ref(self) -> None:
        draft = _draft(_task("t1"), _task("t2", deps=["missing"]))
        issues = validate_draft_structure(draft)
        assert any("unknown_dependency_ref" in i for i in issues)

    def test_detects_unknown_stage_ref(self) -> None:
        draft = _draft(_task("t1", stage_ref="does_not_exist"))
        issues = validate_draft_structure(draft)
        assert any("unknown_stage_ref" in i for i in issues)

    def test_detects_duplicate_refs(self) -> None:
        draft = _draft(_task("t1"), _task("t1"))
        issues = validate_draft_structure(draft)
        assert any("duplicate_task_refs" in i for i in issues)


class TestWorkflowValidation:
    """Integration: a structurally-broken final draft fails fast with a typed error."""

    _NORMALIZED = json.dumps({
        "title": "T", "normalized_goal": "Learn", "category": "programming",
        "definition_of_done_candidates": ["done"],
    })

    _PLANNER = json.dumps({
        "draft": {
            "definition_of_done": "done",
            "stages": [{"ref": "s1", "title": "S", "description": ""}],
            "tasks": [
                {"ref": "t1", "stage_ref": "s1", "title": "T1", "objective": "Do",
                 "instructions": [], "estimated_minutes": 30, "dependency_refs": [],
                 "acceptance_criteria": ["A"], "submission_type": "text",
                 "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                            "pass_score": 0.7}, "required": True},
            ],
            "risks": [],
        }
    })

    _CRITIC = json.dumps({"findings": []})

    _CYCLIC_FINALIZER = json.dumps({
        "draft": {
            "definition_of_done": "done",
            "stages": [{"ref": "s1", "title": "S", "description": ""}],
            "tasks": [
                {"ref": "t1", "stage_ref": "s1", "title": "T1", "objective": "Do",
                 "instructions": [], "estimated_minutes": 30, "dependency_refs": ["t2"],
                 "acceptance_criteria": ["A"], "submission_type": "text",
                 "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                            "pass_score": 0.7}, "required": True},
                {"ref": "t2", "stage_ref": "s1", "title": "T2", "objective": "Do",
                 "instructions": [], "estimated_minutes": 30, "dependency_refs": ["t1"],
                 "acceptance_criteria": ["A"], "submission_type": "text",
                 "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                            "pass_score": 0.7}, "required": True},
            ],
            "risks": [],
        }
    })

    async def test_cyclic_final_draft_raises_typed_error(self) -> None:
        provider = FakeAIProvider()
        provider.add_custom_contents(
            self._NORMALIZED, self._PLANNER, self._CRITIC, self._CYCLIC_FINALIZER
        )
        workflow = AIPlanningWorkflow(provider=provider)
        request = CreatePlanRequest(
            goal=GoalIntakeRequest(goal="Learn Python", category=GoalCategory.PROGRAMMING)
        )

        with pytest.raises(PlanningError) as exc_info:
            await workflow.create_plan(request, None)

        assert exc_info.value.code == "DRAFT_VALIDATION_FAILED"
        assert exc_info.value.stage == "validation"
        assert "dependency_cycle" in exc_info.value.message
