"""工具调度器：管理工具注册与确定性分发。

有界 ReAct 循环已迁移到 LangGraph（``create_react_agent`` + ``ToolNode``），
本模块只保留确定性工具执行（``ToolDispatcher.dispatch``），供非模型驱动的
工具调用路径复用。
"""

from __future__ import annotations

from typing import Any

from ..ai import ToolDefinition
from .runtime import ToolResult
from .tool_spec import ToolSpec


class ToolDispatcher:
    """管理工具注册与分发。"""

    def __init__(self, tools: list[ToolSpec]) -> None:
        self._tools: dict[str, ToolSpec] = {t.name: t for t in tools}

    def to_definitions(self) -> list[ToolDefinition]:
        """返回 provider-neutral 的工具定义列表。"""
        return [t.to_definition() for t in self._tools.values()]

    async def dispatch(
        self, name: str, arguments: dict[str, Any], tool_call_id: str = ""
    ) -> ToolResult:
        """执行一个工具调用。未知工具/异常统一回填，不中断调用方。"""
        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(
                tool_call_id=tool_call_id,
                name=name,
                status="error",
                error=f"unknown_tool: {name}",
            )
        try:
            result = await tool.handler(**arguments)
        except Exception as exc:  # noqa: BLE001 — 工具异常统一回填，不中断调用方
            return ToolResult(
                tool_call_id=tool_call_id,
                name=name,
                status="error",
                error=f"{type(exc).__name__}: {exc}",
            )
        return _coerce_result(name, tool_call_id, result)

    def is_side_effect(self, name: str) -> bool:
        tool = self._tools.get(name)
        return tool.side_effects if tool is not None else False


def _coerce_result(name: str, tool_call_id: str, result: Any) -> ToolResult:
    """把工具 handler 的返回值统一成 ToolResult。"""
    if isinstance(result, ToolResult):
        updates: dict[str, Any] = {}
        if tool_call_id and not result.tool_call_id:
            updates["tool_call_id"] = tool_call_id
        if result.name != name:
            updates["name"] = name
        return result.model_copy(update=updates) if updates else result
    return ToolResult(
        tool_call_id=tool_call_id,
        name=name,
        status="ok",
        output=result,
    )
