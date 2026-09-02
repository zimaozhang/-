"""Tests for the clarify node: human-in-the-loop pause/resume via interrupt().

The ``clarify`` node asks the routed skill's params one at a time. Two offline
paths are exercised:

- ``interrupt()`` → ``create_plan`` raises ``AwaitingUserInputError``, then each
  ``resume_plan(thread_id, answer)`` continues until the plan is done;
- ``answer_provider`` → answers resolve inline, no pause (test-only convenience).
"""

import json

import pytest

from src.ai.fake import FakeAIProvider
from src.schemas.plan import CreatePlanRequest, GoalCategory, GoalIntakeRequest
from src.workflows.planning.errors import AwaitingUserInputError
from src.workflows.planning.workflow import AIPlanningWorkflow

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
})
_PLANNER = json.dumps({"draft": _DRAFT})
_CRITIC = json.dumps({"findings": []})
_FINALIZER = json.dumps({"draft": _DRAFT})

_ANSWERS = {
    "language": "Python",
    "level": "beginner",
    "hours_per_week": "10",
    "goal_outcome": "do_project",
}


def _request() -> CreatePlanRequest:
    return CreatePlanRequest(
        goal=GoalIntakeRequest(goal="Learn Python", category=GoalCategory.PROGRAMMING)
    )


def _provider() -> FakeAIProvider:
    provider = FakeAIProvider()
    provider.add_custom_contents(_NORMALIZED, _PLANNER, _CRITIC, _FINALIZER)
    return provider


class TestClarifyNode:
    async def test_create_plan_pauses_with_awaiting_input(self) -> None:
        workflow = AIPlanningWorkflow(provider=_provider(), enable_clarification=True)

        with pytest.raises(AwaitingUserInputError) as exc_info:
            await workflow.create_plan(_request(), None)

        err = exc_info.value
        assert err.code == "AWAITING_USER_INPUT"
        assert err.param_key == "language"
        assert err.thread_id
        assert "语言" in err.question  # programming skill's first param

    async def test_resume_plan_collects_all_questions_then_returns_plan(self) -> None:
        workflow = AIPlanningWorkflow(provider=_provider(), enable_clarification=True)

        with pytest.raises(AwaitingUserInputError) as exc_info:
            await workflow.create_plan(_request(), None)
        pending = exc_info.value

        seen: list[str] = []
        plan = None
        while True:
            seen.append(pending.param_key)
            try:
                plan = await workflow.resume_plan(pending.thread_id, _ANSWERS[pending.param_key])
                break
            except AwaitingUserInputError as exc:
                pending = exc

        assert seen == ["language", "level", "hours_per_week", "goal_outcome"]
        assert plan is not None
        assert len(plan.tasks) == 1
        assert workflow.call_count == 4

    async def test_answer_provider_resolves_inline_without_pause(self) -> None:
        order = iter(["language", "level", "hours_per_week", "goal_outcome"])
        asked: list[str] = []

        async def answer_provider(question, options):
            key = next(order)
            asked.append(key)
            return _ANSWERS[key]

        workflow = AIPlanningWorkflow(
            provider=_provider(),
            enable_clarification=True,
            answer_provider=answer_provider,
        )

        plan = await workflow.create_plan(_request(), None)

        assert asked == ["language", "level", "hours_per_week", "goal_outcome"]
        assert plan is not None
        assert len(plan.tasks) == 1

    async def test_clarification_disabled_by_default(self) -> None:
        workflow = AIPlanningWorkflow(provider=_provider())  # enable_clarification=False

        plan = await workflow.create_plan(_request(), None)

        assert plan is not None
        assert workflow.call_count == 4
