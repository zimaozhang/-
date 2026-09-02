"""Integration tests for the complete AI planning workflow."""

import json

import pytest

from src.ai.fake import FakeAIProvider
from src.schemas.plan import CreatePlanRequest, GoalCategory, GoalIntakeRequest
from src.workflows.planning.workflow import AIPlanningWorkflow


@pytest.fixture
def provider() -> FakeAIProvider:
    return FakeAIProvider()


@pytest.fixture
def plan_request() -> CreatePlanRequest:
    return CreatePlanRequest(
        goal=GoalIntakeRequest(
            goal="Learn Python and build a simple web scraper",
            category=GoalCategory.PROGRAMMING,
        )
    )


_NORMALIZED = json.dumps({
    "title": "Learn Python", "normalized_goal": "Learn Python and build a web scraper",
    "category": "programming", "definition_of_done_candidates": ["Working scraper with tests"],
    "assumptions": [], "missing_info": [], "scope_boundaries": "Python basics + one scraper",
    "recommended_intensity": "moderate",
})

_PLANNER = json.dumps({
    "draft": {
        "definition_of_done": "Working scraper",
        "stages": [{"ref": "s1", "title": "Build", "description": "Implementation"}],
        "tasks": [
            {"ref": "t1", "stage_ref": "s1", "title": "Install Python", "objective": "Set up",
             "instructions": [], "estimated_minutes": 20, "dependency_refs": [],
             "acceptance_criteria": ["Python runs"], "submission_type": "checklist",
             "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                        "pass_score": 0.7}, "required": True},
            {"ref": "t2", "stage_ref": "s1", "title": "Build scraper", "objective": "Code",
             "instructions": [], "estimated_minutes": 120, "dependency_refs": ["t1"],
             "acceptance_criteria": ["Scraper runs"], "submission_type": "code",
             "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                        "pass_score": 0.7}, "required": True},
        ],
        "risks": [],
    }
})

_CRITIC = json.dumps({"findings": []})

_FINALIZER = json.dumps({
    "draft": {
        "definition_of_done": "Working scraper",
        "stages": [{"ref": "s1", "title": "Build", "description": "Implementation"}],
        "tasks": [
            {"ref": "t1", "stage_ref": "s1", "title": "Install Python", "objective": "Setup",
             "instructions": [], "estimated_minutes": 20, "dependency_refs": [],
             "acceptance_criteria": ["Python runs"], "submission_type": "checklist",
             "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                        "pass_score": 0.7}, "required": True},
            {"ref": "t2", "stage_ref": "s1", "title": "Build scraper", "objective": "Code",
             "instructions": [], "estimated_minutes": 120, "dependency_refs": ["t1"],
             "acceptance_criteria": ["Scraper runs"], "submission_type": "code",
             "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                        "pass_score": 0.7}, "required": True},
        ],
        "risks": [],
    }
})


def _setup_all_stages(provider: FakeAIProvider) -> None:
    """Queue custom content for all 4 planning stages."""
    # 4 stages with AI calls (safety is deterministic for supported goals)
    provider.add_custom_contents(_NORMALIZED, _PLANNER, _CRITIC, _FINALIZER)


class TestAIPlanningWorkflow:
    async def test_workflow_with_safety_block(self, provider) -> None:
        req = CreatePlanRequest(
            goal=GoalIntakeRequest(goal="Diagnose my back pain and suggest treatment")
        )
        workflow = AIPlanningWorkflow(provider=provider)
        from src.workflows.planning.errors import SafetyRejectionError

        with pytest.raises(SafetyRejectionError):
            await workflow.create_plan(req, None)

    async def test_successful_workflow(self, provider, plan_request) -> None:
        _setup_all_stages(provider)
        workflow = AIPlanningWorkflow(provider=provider)
        plan = await workflow.create_plan(plan_request, None)
        assert plan is not None
        assert len(plan.tasks) == 2
        assert workflow.call_count == 4

    async def test_call_count_exact(self, provider, plan_request) -> None:
        _setup_all_stages(provider)
        workflow = AIPlanningWorkflow(provider=provider)
        await workflow.create_plan(plan_request, None)
        assert workflow.call_count == 4

    async def test_no_network_calls(self, provider, plan_request) -> None:
        _setup_all_stages(provider)
        workflow = AIPlanningWorkflow(provider=provider)
        plan = await workflow.create_plan(plan_request, None)
        assert plan is not None

    async def test_call_budget_exceeded(self, provider, plan_request) -> None:
        workflow = AIPlanningWorkflow(provider=provider, max_calls=1)
        _setup_all_stages(provider)
        from src.workflows.planning.errors import PlanningError

        with pytest.raises(PlanningError, match="exceeding budget"):
            await workflow.create_plan(plan_request, None)

    async def test_plan_passes_validation(self, provider, plan_request) -> None:
        _setup_all_stages(provider)
        workflow = AIPlanningWorkflow(provider=provider)
        plan = await workflow.create_plan(plan_request, None)
        from src.domain.state_machine import validate_project_state

        issues = validate_project_state(plan)
        assert not issues, f"Plan validation issues: {issues}"


class TestResearchStage:
    async def test_workflow_with_retriever(self, provider, plan_request) -> None:
        async def _retriever(query, topic="", top_k=4):
            return [
                {
                    "source_id": "s1",
                    "chunk_id": "c1",
                    "title": "Python",
                    "url": "https://docs.python.org",
                    "text": "Python basics",
                },
            ]

        # normalize → research turn 1 (tool call) → research turn 2 (text) → planner → critic → finalizer
        provider.add_custom_contents(_NORMALIZED)
        provider.add_tool_call("search_knowledge", {"query": "python"})
        provider.add_custom_contents("done")
        provider.add_custom_contents(_PLANNER, _CRITIC, _FINALIZER)

        workflow = AIPlanningWorkflow(provider=provider, retriever=_retriever, max_calls=8)
        plan = await workflow.create_plan(plan_request, None)
        assert plan is not None
        assert len(plan.tasks) == 2
        assert workflow.call_count == 6

    async def test_workflow_without_retriever_skips_research(self, provider, plan_request) -> None:
        _setup_all_stages(provider)
        workflow = AIPlanningWorkflow(provider=provider)  # retriever defaults to None
        plan = await workflow.create_plan(plan_request, None)
        assert plan is not None
        assert workflow.call_count == 4
