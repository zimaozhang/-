"""工具调度器 + 有界 ReAct 循环。

这是从"固定流水线"升级为"运行时工具调用"的核心。
模型在循环里自主决定调用哪些工具（澄清/检索/校验），循环有硬上限。
"""

from __future__ import annotations

import json
from typing import Any

from .tool_spec import ToolSpec

# 有界约束（对应 AD-007 的"无自主循环"升级为"有界循环"）
MAX_TOOL_ITERATIONS = 8
TOKEN_BUDGET_PER_RUN = 20000


class ToolDispatcher:
    """管理工具注册与分发。"""

    def __init__(self, tools: list[ToolSpec]) -> None:
        self._tools: dict[str, ToolSpec] = {t.name: t for t in tools}

    def to_openai_tools(self) -> list[dict[str, Any]]:
        return [t.to_openai_tool() for t in self._tools.values()]

    async def dispatch(self, name: str, arguments: dict[str, Any]) -> Any:
        """执行一个工具调用。未知工具返回错误（不抛异常，回填给模型）。"""
        tool = self._tools.get(name)
        if tool is None:
            return {"error": f"unknown_tool: {name}"}
        try:
            return await tool.handler(**arguments)
        except Exception as exc:  # noqa: BLE001 — 工具异常统一回填，不中断循环
            return {"error": f"{type(exc).__name__}: {exc}"}

    def is_side_effect(self, name: str) -> bool:
        return self._tools.get(name, ToolSpec(name, "", {}, None)).side_effects


async def planning_loop(
    *,
    llm_chat,          # async fn(messages, tools) -> chat response with .tool_calls
    dispatcher: ToolDispatcher,
    messages: list[dict],
    max_iterations: int = MAX_TOOL_ITERATIONS,
) -> dict[str, Any]:
    """有界 ReAct 循环：LLM ⇄ 工具，直到模型不再调用工具或超限。

    返回：
      {"final_message": ..., "tool_history": [...], "iterations": N}
    """
    tool_history: list[dict] = []
    for iteration in range(max_iterations):
        response = await llm_chat(messages, dispatcher.to_openai_tools())

        tool_calls = getattr(response, "tool_calls", None) or response.get("tool_calls", [])

        if not tool_calls:
            # 模型认为信息足够，输出最终结果
            return {
                "final_message": response,
                "tool_history": tool_history,
                "iterations": iteration,
            }

        # 回填 assistant 的 tool_calls 消息
        messages.append(_assistant_tool_call_message(response, tool_calls))

        # 逐个执行工具，回填 role=tool 结果
        for call in tool_calls:
            name = call["function"]["name"]
            args = json.loads(call["function"].get("arguments") or "{}")
            result = await dispatcher.dispatch(name, args)
            tool_history.append({"name": name, "arguments": args, "result": result})
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.get("id", name),
                    "name": name,
                    "content": json.dumps(result, ensure_ascii=False, default=str),
                }
            )

    # 超限：返回最后一条 assistant 消息作为降级结果
    return {
        "final_message": messages[-1] if messages else None,
        "tool_history": tool_history,
        "iterations": max_iterations,
        "budget_exceeded": True,
    }


def _assistant_tool_call_message(response: Any, tool_calls: list[dict]) -> dict:
    """构造 assistant 消息（携带 tool_calls）。"""
    content = getattr(response, "content", None) or ""
    return {
        "role": "assistant",
        "content": content,
        "tool_calls": tool_calls,
    }
