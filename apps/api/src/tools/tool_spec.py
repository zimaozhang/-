"""工具规格定义：统一的 Function Calling 工具抽象。

每个工具 = 语义描述（给模型看）+ JSON Schema（校验参数）+ 处理器（执行）。
区分确定性工具（deterministic，如拓扑校验）与 LLM 工具（llm，如查询改写）。
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Literal

ToolHandler = Callable[..., Awaitable[Any]]


@dataclass
class ToolSpec:
    """一个可供模型通过 Function Calling 调用的工具。"""

    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema
    handler: ToolHandler
    mode: Literal["deterministic", "llm"] = "deterministic"
    side_effects: bool = False
    # 是否需要在 planning 循环中把结果回填给模型（检索结果要回填，校验结果可不回填）
    feed_back: bool = True

    def to_openai_tool(self) -> dict[str, Any]:
        """转成 OpenAI-compatible function calling 的 tool 定义。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }
