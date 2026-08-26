"""校验工具：确定性校验计划结构，即时拒绝坏计划。

这是"工具"而非"事后验证"，因为它在 planning 循环里被模型主动调用，
让模型在生成计划前就能自我纠错（例如发现工时超限就重排）。
"""

from __future__ import annotations

from typing import Any

VALIDATE_PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "draft_plan": {"type": "object", "description": "待校验的计划草稿"},
        "hours_per_week": {"type": "number", "description": "每周可投入小时数"},
        "months": {"type": "number", "description": "计划时长（月）"},
    },
    "required": ["draft_plan"],
}


def _check_cycles(tasks: list[dict]) -> list[str]:
    ids = {t["id"] for t in tasks}
    deps = {t["id"]: set(t.get("dependencies", [])) & ids for t in tasks}
    in_degree = {tid: len(deps[tid]) for tid in ids}
    queue = [tid for tid, d in in_degree.items() if d == 0]
    visited = 0
    while queue:
        node = queue.pop()
        visited += 1
        for tid in ids:
            if node in deps[tid]:
                in_degree[tid] -= 1
                if in_degree[tid] == 0:
                    queue.append(tid)
    return [] if visited == len(ids) else ["cycle_detected"]


async def validate_plan(
    draft_plan: dict[str, Any],
    hours_per_week: float = 10,
    months: float = 3,
) -> dict[str, Any]:
    """确定性校验计划，返回 issue 列表。issue 为空即通过。"""
    issues: list[str] = []
    tasks = draft_plan.get("tasks", [])

    # 1. 有任务
    if not tasks:
        issues.append("no_tasks")

    # 2. DAG 无环 + 有入口
    issues.extend(_check_cycles(tasks))
    if not any(not t.get("dependencies", []) for t in tasks):
        issues.append("no_entry_point")

    # 3. 每个任务有验收标准
    if any(not t.get("acceptance_criteria") for t in tasks):
        issues.append("missing_acceptance_criteria")

    # 4. Rubric 权重和为 1
    for t in tasks:
        dims = (t.get("evaluation_rubric") or {}).get("dimensions", [])
        if dims:
            w = sum(d.get("weight", 0) for d in dims)
            if abs(w - 1.0) > 0.01:
                issues.append(f"rubric_weight_sum_error:{t.get('id')}")
                break

    # 5. 工期约束
    if hours_per_week > 0 and months > 0:
        budget = hours_per_week * 4 * months * 60  # 分钟
        total = sum(t.get("estimated_effort_minutes", 0) for t in tasks)
        if total > budget:
            issues.append(
                f"effort_exceeded: {total}min > budget {budget:.0f}min "
                f"({hours_per_week}h/w × {months}m)"
            )

    return {"valid": not issues, "issues": issues}


def build_validate_tool() -> Any:
    """构建 validate_plan 工具。"""
    from .tool_spec import ToolSpec

    return ToolSpec(
        name="validate_plan",
        description=(
            "确定性校验计划结构：DAG 是否无环、有无入口任务、验收标准是否齐全、"
            "Rubric 权重是否=1、总工时是否超预算。生成计划前调用可即时发现错误。"
        ),
        parameters=VALIDATE_PLAN_SCHEMA,
        handler=validate_plan,
        mode="deterministic",
        side_effects=False,
        feed_back=True,  # 把 issue 回填给模型，让模型据此修正
    )
