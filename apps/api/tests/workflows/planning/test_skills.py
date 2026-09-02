"""Integration: skill routing injects domain expertise into the planner."""

import json

from src.ai.fake import FakeAIProvider
from src.ai.models import MessageRole
from src.schemas.plan import CreatePlanRequest, GoalCategory, GoalIntakeRequest
from src.workflows.planning.workflow import AIPlanningWorkflow


class RecordingProvider(FakeAIProvider):
    """Records system prompts so tests can assert skill context reached the planner."""

    def __init__(self) -> None:
        super().__init__()
        self.system_prompts: list[str] = []

    async def generate(self, request):
        for msg in request.messages:
            if msg.role == MessageRole.SYSTEM:
                self.system_prompts.append(msg.content)
        return await super().generate(request)


_DRAFT = {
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

_PLANNER = json.dumps({"draft": _DRAFT})
_CRITIC = json.dumps({"findings": []})
_FINALIZER = json.dumps({"draft": _DRAFT})


class TestSkillInjection:
    async def test_programming_skill_injected_into_planner(self) -> None:
        provider = RecordingProvider()
        provider.add_custom_contents(
            json.dumps({
                "title": "Learn Python", "normalized_goal": "Learn Python",
                "category": "programming", "definition_of_done_candidates": ["done"],
            }),
            _PLANNER, _CRITIC, _FINALIZER,
        )

        workflow = AIPlanningWorkflow(provider=provider)
        request = CreatePlanRequest(
            goal=GoalIntakeRequest(goal="Learn Python", category=GoalCategory.PROGRAMMING)
        )

        plan = await workflow.create_plan(request, None)

        assert plan is not None
        # The programming skill's expertise must appear in the planner's system prompt.
        assert any("编程学习路径规划专家" in p for p in provider.system_prompts)

    async def test_unmapped_category_gets_no_skill_context(self) -> None:
        provider = RecordingProvider()
        provider.add_custom_contents(
            json.dumps({
                "title": "Plan trip", "normalized_goal": "Plan a trip",
                "category": "general_planning", "definition_of_done_candidates": ["done"],
            }),
            _PLANNER, _CRITIC, _FINALIZER,
        )

        workflow = AIPlanningWorkflow(provider=provider)
        request = CreatePlanRequest(
            goal=GoalIntakeRequest(goal="Plan a trip", category=GoalCategory.GENERAL_PLANNING)
        )

        plan = await workflow.create_plan(request, None)

        assert plan is not None
        assert not any("编程学习路径规划专家" in p for p in provider.system_prompts)
