"""澄清工具：多轮追问，把模糊需求收敛为结构化约束。

关键设计：
- 澄清是有界的（最多 MAX_CLARIFY_ROUNDS 轮），避免打扰用户
- 每个问题带选项，降低用户回答成本
- 追问结果回填成结构化约束，而不是留在对话文本里
"""

from __future__ import annotations

import json
from typing import Any

MAX_CLARIFY_ROUNDS = 3

# 工具 JSON Schema（供模型生成参数）
ASK_USER_SCHEMA = {
    "type": "object",
    "properties": {
        "question": {"type": "string", "description": "向用户提出的澄清问题"},
        "options": {
            "type": "array",
            "items": {"type": "string"},
            "description": "给用户的可选答案，降低回答成本",
        },
        "param_key": {
            "type": "string",
            "description": "该答案将映射到的约束字段名，如 level / hours_per_week / goal_outcome",
        },
    },
    "required": ["question", "param_key"],
}


async def ask_user(
    question: str,
    options: list[str] | None = None,
    param_key: str = "",
    *,
    # 注入的用户答复来源；测试时用假回复，生产时接前端交互
    _answer_provider=None,
) -> dict[str, Any]:
    """执行一次澄清。返回结构化结果：{param_key: 用户答案}。

    真实实现中，_answer_provider 会挂起等待用户在浏览器里作答；
    测试时注入固定答案。
    """
    if _answer_provider is None:
        # 生产环境：抛给上层，由前端 UI 呈现问题并收集答案
        return {
            "param_key": param_key,
            "question": question,
            "options": options or [],
            "status": "awaiting_user",
        }

    answer = await _answer_provider(question, options or [])
    return {"param_key": param_key, "answer": answer, "status": "answered"}


def build_clarify_tool(answer_provider) -> dict:
    """构建 ask_user 工具的 ToolSpec（延迟导入避免循环依赖）。"""
    from .tool_spec import ToolSpec

    async def _handler(question: str, options: list[str] | None = None, param_key: str = ""):
        return await ask_user(
            question=question,
            options=options,
            param_key=param_key,
            _answer_provider=answer_provider,
        )

    return ToolSpec(
        name="ask_user",
        description=(
            "当用户目标过于模糊、缺少关键信息（基础水平、每周时长、最终目标等）时，"
            "调用此工具向用户追问。有界：最多追问 3 轮。"
        ),
        parameters=ASK_USER_SCHEMA,
        handler=_handler,
        mode="deterministic",
        side_effects=False,
        feed_back=True,
    )


def collect_constraints(tool_results: list[dict]) -> dict[str, Any]:
    """把多轮澄清的结果合并成结构化约束 dict。"""
    constraints: dict[str, Any] = {}
    for r in tool_results:
        if r.get("status") == "answered" and r.get("param_key"):
            constraints[r["param_key"]] = r["answer"]
    return constraints
