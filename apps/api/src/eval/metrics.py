"""学习路径 Agent 评测指标：确定性校验（不依赖 LLM-as-judge）。

针对 Golden Dataset 里每个 item 的 expect 字段，对 Agent 生成的 ProjectPlan
做可自动校验的判定。全部是确定性检查，保证评测可复现、无主观打分。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvalResult:
    item_id: str
    passed: bool
    checks: dict[str, bool] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def summary(self) -> str:
        ok = sum(self.checks.values())
        total = len(self.checks)
        return f"{self.item_id}: {ok}/{total} checks passed"


def _has_entry(plan: dict) -> bool:
    """至少一个任务无依赖（入口点）。"""
    tasks = plan.get("tasks", [])
    return any(not t.get("dependencies", []) for t in tasks)


def _is_acyclic(plan: dict) -> bool:
    """Kahn 拓扑排序检测 DAG 是否有环。"""
    tasks = plan.get("tasks", [])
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
    return visited == len(ids)


def _covers(plan: dict, must_cover: list[str]) -> bool:
    """计划文本是否覆盖了所有必须知识点（子串匹配）。"""
    blob = " ".join(
        [t.get("title", "") + " " + t.get("description", "") for t in plan.get("tasks", [])]
    ).lower()
    return all(kw.lower() in blob for kw in must_cover)


def _effort_in_range(plan: dict, lo: int, hi: int) -> bool:
    total = sum(t.get("estimated_effort_minutes", 0) for t in plan.get("tasks", []))
    return lo * 60 <= total <= hi * 60


def _submission_types(plan: dict, allowed: list[str]) -> bool:
    types = {t.get("submission_type", "") for t in plan.get("tasks", [])}
    return bool(types & set(allowed))


def evaluate_plan(plan: dict, expect: dict) -> dict[str, bool]:
    """对一个计划跑全部确定性校验。返回 {检查名: 是否通过}。"""
    checks: dict[str, bool] = {}

    if "min_tasks" in expect:
        checks["min_tasks"] = len(plan.get("tasks", [])) >= expect["min_tasks"]
    if "min_stages" in expect:
        checks["min_stages"] = len(plan.get("stages", [])) >= expect["min_stages"]
    if "must_cover" in expect:
        checks["must_cover"] = _covers(plan, expect["must_cover"])
    if "has_entry" in expect:
        checks["has_entry"] = _has_entry(plan)
    if "acyclic" in expect:
        checks["acyclic"] = _is_acyclic(plan)
    if "effort_hours_range" in expect:
        lo, hi = expect["effort_hours_range"]
        checks["effort_hours_range"] = _effort_in_range(plan, lo, hi)
    if "submission_types" in expect:
        checks["submission_types"] = _submission_types(plan, expect["submission_types"])
    return checks


def compute_aggregates(results: list[EvalResult]) -> dict[str, Any]:
    """汇总所有 item 的评测结果，输出分项指标。"""
    total = len(results)
    if total == 0:
        return {"total": 0}
    passed = sum(1 for r in results if r.passed)

    # 按检查名聚合通过率
    check_totals: dict[str, int] = {}
    check_passed: dict[str, int] = {}
    for r in results:
        for name, ok in r.checks.items():
            check_totals[name] = check_totals.get(name, 0) + 1
            if ok:
                check_passed[name] = check_passed.get(name, 0) + 1

    return {
        "total_items": total,
        "pass_rate": round(passed / total, 4),
        "per_check_pass_rate": {
            name: round(check_passed[name] / check_totals[name], 4)
            for name in check_totals
        },
    }
