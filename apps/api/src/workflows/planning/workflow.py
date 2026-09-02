"""Bounded AI planning workflow, orchestrated as a LangGraph ``StateGraph``.

Stages: safety → normalize → route skill → optional clarify (interrupt) →
optional agent (tool use) → plan → critique → finalize → deterministic validate →
assemble. When ``enable_clarification`` is on and a skill has params to ask, the
run pauses with ``AwaitingUserInputError``; resume via ``resume_plan``.

The orchestration now lives in :mod:`.graph` (a compiled ``StateGraph``); this
class is a thin facade that keeps the ``create_plan(request, context) -> ProjectPlan``
signature and wires up the provider / limits / retriever into the graph.
"""

from __future__ import annotations

import uuid

from langgraph.types import Command

from ...ai import AIProvider
from ...schemas.plan import CreatePlanRequest, ProjectPlan
from ...skills import get_registry
from ..interfaces import WorkflowContext
from .context import PLANNING_CONTEXT_VERSION
from .errors import AwaitingUserInputError
from .graph import build_planning_graph

# ── Configurable defaults ─────────────────────────────────────

DEFAULT_MAX_STAGES = 5
DEFAULT_MAX_TASKS = 30
DEFAULT_MAX_MINUTES = 2400  # 40 hours
DEFAULT_MAX_CRITERIA = 5
# 需覆盖 agent 检索循环（最多 MAX_TOOL_ITERATIONS 次工具调用）+ normalize/spec/plan/critic/finalize 五阶段。
DEFAULT_MAX_CALLS = 20


class AIPlanningWorkflow:
    """Real AI planning workflow using the configured provider."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        max_stages: int = DEFAULT_MAX_STAGES,
        max_tasks: int = DEFAULT_MAX_TASKS,
        max_minutes: int = DEFAULT_MAX_MINUTES,
        max_criteria: int = DEFAULT_MAX_CRITERIA,
        max_calls: int = DEFAULT_MAX_CALLS,
        context_version: str = PLANNING_CONTEXT_VERSION,
        retriever=None,
        web_search_fn=None,
        answer_provider=None,
        skill_registry=None,
        enable_clarification: bool = False,
    ) -> None:
        self._provider = provider
        self._max_stages = max_stages
        self._max_tasks = max_tasks
        self._max_minutes = max_minutes
        self._max_criteria = max_criteria
        self._max_calls = max_calls
        self._context_version = context_version
        self._retriever = retriever
        self._web_search_fn = web_search_fn
        self._answer_provider = answer_provider
        self._enable_clarification = enable_clarification
        self._skill_registry = skill_registry if skill_registry is not None else get_registry()
        self._graph = build_planning_graph(
            provider,
            max_stages=max_stages,
            max_tasks=max_tasks,
            max_minutes=max_minutes,
            max_criteria=max_criteria,
            max_calls=max_calls,
            retriever=retriever,
            web_search_fn=web_search_fn,
            skill_registry=self._skill_registry,
            answer_provider=answer_provider,
            enable_clarification=enable_clarification,
        )
        self._call_count = 0

    @property
    def call_count(self) -> int:
        return self._call_count

    async def create_plan(
        self,
        request: CreatePlanRequest,
        context: WorkflowContext | None,
    ) -> ProjectPlan:
        goal = request.goal.goal
        constraints = request.goal.constraints.model_dump() if request.goal.constraints else None
        thread_id = context.correlation_id if context and context.correlation_id else uuid.uuid4().hex

        initial_state = {
            "goal": goal,
            "constraints": constraints,
            "normalized": None,
            "skill_context": "",
            "evidence_context": "",
            "clarify_questions": [],
            "clarify_index": 0,
            "clarifications": {},
            "draft": None,
            "critic": None,
            "final_draft": None,
            "validation_issues": [],
            "product_spec": None,
            "plan": None,
            "calls": 0,
        }

        result = await self._graph.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": thread_id}},
        )
        self._raise_if_interrupted(result, thread_id)
        self._call_count = result.get("calls", 0)
        return result["plan"]

    async def resume_plan(self, thread_id: str, answer: str) -> ProjectPlan:
        """Resume a paused run with the user's answer to the pending question.

        ``LangGraph``'s ``interrupt()`` returns the resume value in place, so the
        graph continues from the ``clarify`` node it paused at. If more questions
        remain, this raises ``AwaitingUserInputError`` again (with the same
        ``thread_id``); otherwise it returns the finished plan.
        """
        result = await self._graph.ainvoke(
            Command(resume=answer),
            config={"configurable": {"thread_id": thread_id}},
        )
        self._raise_if_interrupted(result, thread_id)
        self._call_count = result.get("calls", 0)
        return result["plan"]

    @staticmethod
    def _raise_if_interrupted(result: dict, thread_id: str) -> None:
        """Turn a paused run (``ainvoke`` returns ``__interrupt__``) into a typed error.

        LangGraph does NOT raise on ``interrupt()`` — it returns state carrying a
        ``__interrupt__`` list. We surface the first pending question so the caller
        can render it and resume via ``resume_plan``.
        """
        interrupts = result.get("__interrupt__")
        if not interrupts:
            return
        value = interrupts[0].value
        raise AwaitingUserInputError(
            thread_id=thread_id,
            question=value.get("question", ""),
            options=value.get("options") or [],
            param_key=value.get("param_key", ""),
        )
