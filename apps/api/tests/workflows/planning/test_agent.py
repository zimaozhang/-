"""Tests for the agent node: search evidence flows into the planner via the graph."""

import json

from src.ai.fake import FakeAIProvider
from src.ai.models import MessageRole
from src.schemas.plan import CreatePlanRequest, GoalCategory, GoalIntakeRequest
from src.workflows.planning.workflow import AIPlanningWorkflow


class RecordingProvider(FakeAIProvider):
    """Records every message the provider sees, to assert evidence/context flows."""

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[tuple[MessageRole, str]] = []

    async def generate(self, request):
        for msg in request.messages:
            self.messages.append((msg.role, msg.content))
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

_NORMALIZED = json.dumps({
    "title": "Learn Python", "normalized_goal": "Learn Python",
    "category": "programming", "definition_of_done_candidates": ["done"],
    "missing_info": [],
})
_PLANNER = json.dumps({"draft": _DRAFT})
_CRITIC = json.dumps({"findings": []})
_FINALIZER = json.dumps({"draft": _DRAFT})


async def _retriever(query, topic="", top_k=4):
    return [{"source_id": "s1", "chunk_id": "c1", "title": "Python",
             "url": "https://docs.python.org", "text": "Python basics"}]


async def _web_search_fn(query, max_results=5):
    return [{"source_id": "docs.python.org", "title": "Python",
             "url": "https://docs.python.org", "text": "Web Python reference"}]


def _request() -> CreatePlanRequest:
    return CreatePlanRequest(
        goal=GoalIntakeRequest(goal="Learn Python", category=GoalCategory.PROGRAMMING)
    )


class TestAgentEvidence:
    async def test_search_evidence_reaches_planner(self) -> None:
        provider = RecordingProvider()
        provider.add_custom_contents(_NORMALIZED)
        provider.add_tool_call("search_knowledge", {"query": "python"})
        provider.add_custom_contents("done")
        provider.add_custom_contents(_PLANNER, _CRITIC, _FINALIZER)

        workflow = AIPlanningWorkflow(provider=provider, retriever=_retriever, max_calls=8)
        plan = await workflow.create_plan(_request(), None)

        assert plan is not None
        assert len(plan.tasks) == 1
        # normalize(1) + agent(2: tool-call turn + stop turn) + planner + critic + finalizer
        assert workflow.call_count == 6
        # Evidence retrieved by the agent must reach the planner's user message.
        assert any("Python basics" in content
                   for role, content in provider.messages if role == MessageRole.USER)

    async def test_web_search_evidence_reaches_planner(self) -> None:
        provider = RecordingProvider()
        provider.add_custom_contents(_NORMALIZED)
        provider.add_tool_call("web_search", {"query": "python"})
        provider.add_custom_contents("done")
        provider.add_custom_contents(_PLANNER, _CRITIC, _FINALIZER)

        workflow = AIPlanningWorkflow(provider=provider, web_search_fn=_web_search_fn, max_calls=8)
        plan = await workflow.create_plan(_request(), None)

        assert plan is not None
        assert len(plan.tasks) == 1
        assert workflow.call_count == 6
        # Web evidence retrieved by the agent must reach the planner's user message.
        assert any("Web Python reference" in content
                   for role, content in provider.messages if role == MessageRole.USER)

    async def test_no_retriever_skips_agent(self) -> None:
        provider = RecordingProvider()
        provider.add_custom_contents(_NORMALIZED, _PLANNER, _CRITIC, _FINALIZER)

        workflow = AIPlanningWorkflow(provider=provider)  # no retriever → agent bypassed
        plan = await workflow.create_plan(_request(), None)

        assert plan is not None
        assert workflow.call_count == 4
        assert not any("Python basics" in content for _, content in provider.messages)
