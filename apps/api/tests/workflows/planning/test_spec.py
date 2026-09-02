"""Tests for the vibe-coding spec generator + graph wiring."""

import json

import pytest

from src.ai.fake import FakeAIProvider
from src.schemas.plan import (
    CreatePlanRequest,
    GoalCategory,
    GoalIntakeRequest,
)
from src.workflows.planning.errors import PlanningError
from src.workflows.planning.models import NormalizedGoalOutput
from src.workflows.planning.spec import run_spec_generator, spec_to_context
from src.workflows.planning.workflow import AIPlanningWorkflow


@pytest.fixture
def provider() -> FakeAIProvider:
    return FakeAIProvider()


def _normalized(category: str = "vibe_coding") -> NormalizedGoalOutput:
    return NormalizedGoalOutput(
        title="Expense tracker",
        normalized_goal="Build an app that auto-categorizes expenses",
        category=GoalCategory(category),
        definition_of_done_candidates=["Working expense tracker"],
        assumptions=[],
        missing_info=[],
        scope_boundaries="MVP only",
        recommended_intensity="moderate",
    )


_SPEC = json.dumps({
    "spec": {
        "problem_statement": "An app that auto-categorizes expenses.",
        "target_users": ["individuals tracking spending"],
        "core_user_flows": ["Add an expense", "View a monthly report"],
        "features": [
            {
                "name": "Add expense",
                "priority": "must",
                "description": "Create an expense entry",
                "acceptance_criteria": ["expense is saved and listed"],
            },
        ],
        "data_model": [
            {
                "name": "Expense",
                "fields": [
                    {"name": "id", "type": "string", "description": "unique id"},
                    {"name": "amount", "type": "number", "description": "amount"},
                ],
                "relationships": [],
            },
        ],
        "api_contract": [
            {"method": "POST", "path": "/api/expenses", "description": "Create expense"},
        ],
        "tech_stack": {
            "languages": ["TypeScript"],
            "frontend": "Next.js",
            "backend": "Node",
            "database": "SQLite",
            "rationale": "simplest viable",
        },
        "non_goals": ["no user accounts", "no payments"],
        "mvp_scope": "add + list expenses",
    }
})

_NORMALIZED_VIBE = json.dumps({
    "title": "Expense tracker",
    "normalized_goal": "Build an app that auto-categorizes expenses",
    "category": "vibe_coding",
    "definition_of_done_candidates": ["Working expense tracker"],
    "assumptions": [], "missing_info": [], "scope_boundaries": "MVP",
    "recommended_intensity": "moderate",
})

_PLANNER = json.dumps({
    "draft": {
        "definition_of_done": "Working expense tracker",
        "stages": [{"ref": "s1", "title": "Build", "description": "Implementation"}],
        "tasks": [
            {"ref": "t1", "stage_ref": "s1", "title": "Scaffold app", "objective": "Set up",
             "instructions": [], "estimated_minutes": 30, "dependency_refs": [],
             "acceptance_criteria": ["App runs"], "submission_type": "code",
             "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                        "pass_score": 0.7}, "required": True},
        ],
        "risks": [],
    }
})

_CRITIC = json.dumps({"findings": []})

_FINALIZER = json.dumps({
    "draft": {
        "definition_of_done": "Working expense tracker",
        "stages": [{"ref": "s1", "title": "Build", "description": "Implementation"}],
        "tasks": [
            {"ref": "t1", "stage_ref": "s1", "title": "Scaffold app", "objective": "Set up",
             "instructions": [], "estimated_minutes": 30, "dependency_refs": [],
             "acceptance_criteria": ["App runs"], "submission_type": "code",
             "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                        "pass_score": 0.7}, "required": True},
        ],
        "risks": [],
    }
})


class TestRunSpecGenerator:
    async def test_generates_spec(self, provider) -> None:
        provider.add_custom_contents(_SPEC)
        output = await run_spec_generator(_normalized(), {}, "", provider)
        assert output.spec.problem_statement.startswith("An app")
        assert output.spec.features[0].priority == "must"
        assert output.spec.tech_stack.frontend == "Next.js"

    async def test_failure_raises_planning_error(self, provider) -> None:
        provider.add_custom_contents("not json at all")
        with pytest.raises(PlanningError) as exc_info:
            await run_spec_generator(_normalized(), {}, "", provider)
        assert exc_info.value.code == "SPEC_GENERATION_FAILED"


class TestSpecToContext:
    def test_none_returns_empty(self) -> None:
        assert spec_to_context(None) == ""

    def test_renders_key_fields(self) -> None:
        from src.workflows.planning.models import SpecOutput
        spec = SpecOutput.model_validate_json(_SPEC).spec
        ctx = spec_to_context(spec)
        assert "Problem: An app that auto-categorizes expenses." in ctx
        assert "Next.js" in ctx
        assert "Non-goals" in ctx


class TestVibeCodingWorkflow:
    async def test_vibe_coding_goal_produces_spec(self, provider) -> None:
        provider.add_custom_contents(_NORMALIZED_VIBE, _SPEC, _PLANNER, _CRITIC, _FINALIZER)
        workflow = AIPlanningWorkflow(provider=provider)
        req = CreatePlanRequest(
            goal=GoalIntakeRequest(goal="Build an expense tracker")
        )
        plan = await workflow.create_plan(req, None)
        assert plan.product_spec is not None
        assert plan.product_spec.problem_statement.startswith("An app")
        # normalize + spec + planner + critic + finalizer = 5 AI calls
        assert workflow.call_count == 5

    async def test_non_vibe_coding_goal_has_no_spec(self, provider) -> None:
        # programming goal → no spec node AI call
        provider.add_custom_contents(
            json.dumps({
                "title": "Learn Python", "normalized_goal": "Learn Python",
                "category": "programming",
                "definition_of_done_candidates": ["Working scraper"],
                "assumptions": [], "missing_info": [], "scope_boundaries": "x",
                "recommended_intensity": "moderate",
            }),
            _PLANNER, _CRITIC, _FINALIZER,
        )
        workflow = AIPlanningWorkflow(provider=provider)
        req = CreatePlanRequest(
            goal=GoalIntakeRequest(goal="Learn Python", category=GoalCategory.PROGRAMMING)
        )
        plan = await workflow.create_plan(req, None)
        assert plan.product_spec is None
        assert workflow.call_count == 4
