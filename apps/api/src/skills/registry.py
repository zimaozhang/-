"""Skill 注册表：加载、路由、渐进式披露（progressive disclosure）。

设计要点：
- 注册表只加载每个 skill 的 name/description/when_to_use/params（~200 token），
  用于路由；命中后才加载完整 system_prompt（省 token）。
- Skill 是数据文件（JSON），新增技能不改代码。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_SKILL_DIR = Path(__file__).resolve().parent

# 路由阶段只看这些字段，避免把所有 skill 全文塞进 prompt
_SUMMARY_FIELDS = ("name", "version", "description", "when_to_use", "params")


class Skill:
    """一个已加载的完整 skill。"""

    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data
        self.name: str = data["name"]
        self.version: str = data["version"]
        self.category: str = data.get("category", "")
        self.description: str = data["description"]
        self.when_to_use: str = data["when_to_use"]
        self.params: dict[str, Any] = data.get("params", {})

    @property
    def system_prompt(self) -> str:
        return self.data["system_prompt"]

    @property
    def stage_templates(self) -> list[dict]:
        return self.data.get("stage_templates", [])

    @property
    def pitfalls(self) -> list[str]:
        return self.data.get("pitfalls", [])

    @property
    def effort_estimates(self) -> dict:
        return self.data.get("effort_estimates", {})

    def summary(self) -> dict[str, Any]:
        """路由阶段使用的轻量描述，不含 system_prompt。"""
        return {k: self.data.get(k) for k in _SUMMARY_FIELDS}

    def param_question_specs(self) -> list[dict[str, Any]]:
        """返回需要向用户澄清的结构化问题列表（按 params 顺序）。

        每项为 ``{"param_key", "question", "options"}``：``options`` 来自 ``enum``
        参数的 ``values``（无枚举时为 ``[]``）。供 clarify 节点逐题追问、把答案
        回填成结构化约束（而非留在对话文本里）。
        """
        specs: list[dict[str, Any]] = []
        for name, spec in self.params.items():
            ask = spec.get("ask")
            if not ask:
                continue
            specs.append({
                "param_key": name,
                "question": ask,
                "options": list(spec.get("values") or []),
            })
        return specs

    def param_questions(self) -> list[str]:
        """返回该 skill 需要向用户澄清的问题文本列表（按 params 顺序）。"""
        return [spec["question"] for spec in self.param_question_specs()]


class SkillRegistry:
    """加载 skill 目录下所有 JSON，并提供路由。"""

    def __init__(self, skill_dir: Path | None = None) -> None:
        self._dir = skill_dir or _SKILL_DIR
        self._skills: dict[str, Skill] = {}
        self._load_all()

    def _load_all(self) -> None:
        for f in sorted(self._dir.glob("*.json")):
            data = json.loads(f.read_text("utf-8"))
            self._skills[data["name"]] = Skill(data)

    def list_summaries(self) -> list[dict[str, Any]]:
        """用于路由 prompt 的轻量技能清单。"""
        return [s.summary() for s in self._skills.values()]

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def route(self, category: str) -> Skill | None:
        """Deterministic routing by goal category (reuses the normalizer's
        classification). Returns None for categories with no matching skill."""
        for skill in self._skills.values():
            if skill.category == category:
                return skill
        return None

    def all(self) -> list[Skill]:
        return list(self._skills.values())

    def route_prompt(self) -> str:
        """生成路由 prompt：让 LLM 从技能清单里选一个最匹配的。"""
        summaries = json.dumps(self.list_summaries(), ensure_ascii=False, indent=2)
        return (
            "根据用户的学习目标，从以下技能清单中选择最匹配的一个技能。"
            "只返回技能 name。\n\n"
            f"技能清单：\n{summaries}"
        )


_registry: SkillRegistry | None = None


def get_registry() -> SkillRegistry:
    global _registry
    if _registry is None:
        _registry = SkillRegistry()
    return _registry
