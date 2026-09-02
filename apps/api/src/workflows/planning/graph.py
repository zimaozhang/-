"""Planning workflow as a LangGraph ``StateGraph``.

The orchestration (safety → normalize → route skill → optional clarify → optional
agent → spec → plan → critique → finalize → validate → assemble) is a compiled graph.
Each node is a thin wrapper over an existing stage function (unchanged). New pieces:

- the ``agent`` node runs LangGraph's prebuilt ``create_react_agent`` — full
  LangChain message types + ``ToolNode`` — instead of the old hand-rolled ReAct loop;
- the ``clarify`` node asks the routed skill's params one at a time via
  ``interrupt()`` (human-in-the-loop pause/resume);
- the ``spec`` node generates a ``ProductSpec`` (only for ``vibe_coding`` goals)
  and feeds it into the planner as grounded task context.

The model never executes tools; ``create_react_agent``'s ``ToolNode`` does. Our
``DoneAIChatModel`` adapter lets ``create_react_agent`` drive the provider-neutral
``AIProvider`` (so ``FakeAIProvider`` keeps tests offline).
"""

from __future__ import annotations

from typing import Any, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import create_react_agent
from langgraph.types import interrupt

from ...ai import AIProvider
from ...ai.langchain import DoneAIChatModel
from ...schemas.plan import GoalCategory, ProductSpec, ProjectPlan
from ...skills.registry import SkillRegistry
from ...tools.langchain import to_langchain_tool
from ...tools.runtime import ToolResult
from ...tools.search_knowledge import build_context_from_results, build_search_tool
from ...tools.web_search import build_web_search_tool
from ...tracing import trace_stage
from .assembler import assemble_project_plan
from .critic import run_critic
from .errors import PlanningError, SafetyRejectionError
from .finalizer import run_finalizer
from .models import CriticOutput, DraftPlan, NormalizedGoalOutput
from .normalizer import run_normalizer
from .planner import run_planner
from .prompts import AGENT_SYSTEM, AGENT_USER
from .safety import run_safety_guard
from .spec import run_spec_generator, spec_to_context
from .validation import validate_draft_structure

# 有界约束：agent 工具循环的硬上限（对应 AD-007 的"有界可观察状态机"）。
MAX_TOOL_ITERATIONS = 8


class PlanningState(TypedDict, total=False):
    goal: str
    constraints: dict | None
    normalized: NormalizedGoalOutput | None
    skill_context: str
    evidence_context: str
    clarify_questions: list[dict]
    clarify_index: int
    clarifications: dict
    draft: DraftPlan | None
    critic: CriticOutput | None
    final_draft: DraftPlan | None
    validation_issues: list[str]
    product_spec: ProductSpec | None
    plan: ProjectPlan | None
    calls: int


def build_planning_graph(
    provider: AIProvider,
    *,
    max_stages: int,
    max_tasks: int,
    max_minutes: int,
    max_criteria: int,
    max_calls: int,
    retriever: Any = None,
    web_search_fn: Any = None,
    skill_registry: SkillRegistry,
    checkpointer: Any = None,
    answer_provider: Any = None,
    enable_clarification: bool = False,
):
    """Build the compiled planning graph.

    ``retriever`` enables the ``agent`` node (search via ``create_react_agent``).
    When ``None``, the agent node is bypassed and planning proceeds directly.

    ``enable_clarification`` turns on the ``clarify`` node, which asks the routed
    skill's ``param_question_specs()`` one at a time. With an ``answer_provider``
    (tests) it resolves inline; without one it calls ``interrupt()`` and pauses for
    a ``Command(resume=answer)`` (human-in-the-loop).
    """
    checkpointer = checkpointer if checkpointer is not None else InMemorySaver()

    # ── Traced stage wrappers (no-op unless LangSmith tracing is enabled) ──
    # 结构化阶段（safety/normalize/spec/plan/critic/finalize）直接调用
    # provider.generate_structured，绕过 LangChain，因此不会被 LangSmith 自动追踪；
    # 这里在 build 时包一层 traceable，让每个阶段作为具名 run 嵌套在图节点下。
    run_safety = trace_stage("safety", run_safety_guard)
    run_normalize = trace_stage("normalize", run_normalizer)
    run_spec = trace_stage("spec", run_spec_generator)
    run_plan = trace_stage("planner", run_planner)
    run_critique = trace_stage("critic", run_critic)
    run_finalize = trace_stage("finalizer", run_finalizer)

    # ── Agent subgraph (only when we can actually back at least one tool) ──
    tools: list = []
    if retriever is not None:
        tools.append(to_langchain_tool(build_search_tool(retriever)))
    if web_search_fn is not None:
        tools.append(to_langchain_tool(build_web_search_tool(web_search_fn)))

    react_agent = None
    if tools:
        model = DoneAIChatModel(provider)
        react_agent = create_react_agent(
            model,
            tools=tools,
            prompt=AGENT_SYSTEM,
        )

    # ── Nodes (thin wrappers over the existing stage functions) ──

    async def safety(state: PlanningState) -> dict:
        decision = await run_safety(state["goal"], provider)
        if decision.verdict in ("unsupported", "unsafe"):
            raise SafetyRejectionError(decision.reason, code=decision.code)
        return {}

    async def normalize(state: PlanningState) -> dict:
        normalized = await run_normalize(state["goal"], state.get("constraints"), provider)
        return {"normalized": normalized, "calls": state["calls"] + 1}

    async def route_skill(state: PlanningState) -> dict:
        normalized = state["normalized"]
        skill = skill_registry.route(normalized.category.value)
        questions: list[dict] = []
        if enable_clarification and skill is not None:
            questions = skill.param_question_specs()
        return {
            "skill_context": skill.system_prompt if skill is not None else "",
            "clarify_questions": questions,
        }

    async def clarify(state: PlanningState) -> dict:
        questions = state.get("clarify_questions", [])
        index = state.get("clarify_index", 0)
        if index >= len(questions):
            return {}
        spec = questions[index]

        if answer_provider is not None:
            answer = await answer_provider(spec["question"], spec["options"])
        else:
            answer = interrupt({
                "question": spec["question"],
                "options": spec["options"],
                "param_key": spec["param_key"],
            })

        clarifications = dict(state.get("clarifications", {}))
        clarifications[spec["param_key"]] = answer
        return {"clarifications": clarifications, "clarify_index": index + 1}

    async def agent(state: PlanningState) -> dict:
        if react_agent is None:
            return {}
        normalized = state["normalized"]
        user_message = AGENT_USER.format(
            goal=normalized.normalized_goal,
            category=normalized.category.value,
            missing_info=", ".join(normalized.missing_info) or "（无）",
        )
        recursion_limit = 2 * MAX_TOOL_ITERATIONS + 1
        try:
            result = await react_agent.ainvoke(
                {"messages": [HumanMessage(content=user_message)]},
                config={"recursion_limit": recursion_limit},
            )
        except GraphRecursionError:
            # 超限降级：把已用轮数计入 calls，但不注入证据（保持有界，不崩溃）。
            return {"evidence_context": "", "calls": state["calls"] + MAX_TOOL_ITERATIONS}

        evidence_results: list[ToolResult] = []
        model_calls = 0
        for msg in result.get("messages", []):
            if isinstance(msg, AIMessage):
                model_calls += 1
            elif isinstance(msg, ToolMessage) and msg.name in ("search_knowledge", "web_search"):
                try:
                    parsed = ToolResult.model_validate_json(msg.content)
                except Exception:  # noqa: BLE001 — 单个工具结果解析失败不影响其它证据
                    continue
                if parsed.status == "ok":
                    evidence_results.append(parsed)

        return {
            "evidence_context": build_context_from_results(evidence_results),
            "calls": state["calls"] + model_calls,
        }

    async def spec(state: PlanningState) -> dict:
        # 仅 vibe_coding 目标生成产品/技术规格；其它类别保持原路径不变。
        normalized = state["normalized"]
        if normalized.category != GoalCategory.VIBE_CODING:
            return {"product_spec": None}
        output = await run_spec(
            normalized,
            state.get("clarifications"),
            state.get("evidence_context", ""),
            provider,
        )
        return {"product_spec": output.spec, "calls": state["calls"] + 1}

    async def plan(state: PlanningState) -> dict:
        constraints = state.get("constraints")
        clarifications = state.get("clarifications")
        if clarifications:
            merged = dict(constraints or {})
            merged.update(clarifications)
            constraints = merged
        output = await run_plan(
            state["normalized"], constraints,
            max_stages, max_tasks, max_minutes, max_criteria,
            provider,
            evidence=state.get("evidence_context", ""),
            skill_context=state.get("skill_context", ""),
            spec_context=spec_to_context(state.get("product_spec")),
        )
        return {"draft": output.draft, "calls": state["calls"] + 1}

    async def critique(state: PlanningState) -> dict:
        output = await run_critique(state["goal"], state["draft"], provider)
        return {"critic": output, "calls": state["calls"] + 1}

    async def finalize(state: PlanningState) -> dict:
        output = await run_finalize(state["goal"], state["draft"], state["critic"], provider)
        return {"final_draft": output.draft, "calls": state["calls"] + 1}

    async def validate(state: PlanningState) -> dict:
        calls = state["calls"]
        if calls > max_calls:
            raise PlanningError(
                code="CALL_BUDGET_EXCEEDED",
                message=f"Planning used {calls} calls, exceeding budget of {max_calls}",
                stage="workflow",
            )
        issues = validate_draft_structure(state["final_draft"])
        if issues:
            raise PlanningError(
                code="DRAFT_VALIDATION_FAILED",
                message="Draft plan failed structural validation: " + "; ".join(issues),
                stage="validation",
            )
        return {"validation_issues": []}

    async def assemble(state: PlanningState) -> dict:
        plan = assemble_project_plan(
            state["normalized"], state["final_draft"], state["goal"],
            product_spec=state.get("product_spec"),
        )
        return {"plan": plan}

    def route_after_skill(state: PlanningState) -> str:
        if state.get("clarify_questions"):
            return "clarify"
        return "agent" if react_agent is not None else "spec"

    def route_after_clarify(state: PlanningState) -> str:
        questions = state.get("clarify_questions", [])
        index = state.get("clarify_index", 0)
        if index < len(questions):
            return "clarify"
        return "agent" if react_agent is not None else "spec"

    # ── Wiring ──
    builder = StateGraph(PlanningState)
    builder.add_node("safety", safety)
    builder.add_node("normalize", normalize)
    builder.add_node("route_skill", route_skill)
    builder.add_node("clarify", clarify)
    builder.add_node("agent", agent)
    builder.add_node("spec", spec)
    builder.add_node("plan", plan)
    builder.add_node("critique", critique)
    builder.add_node("finalize", finalize)
    builder.add_node("validate", validate)
    builder.add_node("assemble", assemble)

    builder.add_edge(START, "safety")
    builder.add_edge("safety", "normalize")
    builder.add_edge("normalize", "route_skill")
    builder.add_conditional_edges(
        "route_skill", route_after_skill, {"clarify": "clarify", "agent": "agent", "spec": "spec"}
    )
    builder.add_conditional_edges(
        "clarify", route_after_clarify, {"clarify": "clarify", "agent": "agent", "spec": "spec"}
    )
    builder.add_edge("agent", "spec")
    builder.add_edge("spec", "plan")
    builder.add_edge("plan", "critique")
    builder.add_edge("critique", "finalize")
    builder.add_edge("finalize", "validate")
    builder.add_edge("validate", "assemble")
    builder.add_edge("assemble", END)

    return builder.compile(checkpointer=checkpointer)


__all__ = ["PlanningState", "build_planning_graph", "MAX_TOOL_ITERATIONS"]
