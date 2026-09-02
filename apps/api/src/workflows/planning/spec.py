"""Product/technical spec generator — one bounded AI call for vibe-coding goals.

Turns the normalized goal + clarification answers + retrieved evidence into a
structured :class:`~schemas.plan.ProductSpec` (PRD, data model, API contract,
tech stack, non-goals). Mirrors the ``run_planner`` pattern: a single
``generate_structured`` call with a typed ``SpecOutput`` result.
"""

from __future__ import annotations

import json

from ...ai import AIProvider, Message, MessageRole, StructuredAIRequest
from ...schemas.plan import ProductSpec
from .errors import PlanningError
from .models import NormalizedGoalOutput, SpecOutput
from .prompts import SPEC_SYSTEM, SPEC_USER


async def run_spec_generator(
    normalized: NormalizedGoalOutput,
    clarifications: dict | None,
    evidence: str,
    provider: AIProvider,
) -> SpecOutput:
    """Generate a product spec from a normalized vibe-coding goal."""
    clarifications_str = (
        json.dumps(clarifications or {}, ensure_ascii=False, indent=2)
        if clarifications
        else "（无）"
    )
    evidence_block = evidence or "（无检索证据）"

    try:
        result = await provider.generate_structured(
            StructuredAIRequest(
                messages=[
                    Message(role=MessageRole.SYSTEM, content=SPEC_SYSTEM),
                    Message(
                        role=MessageRole.USER,
                        content=SPEC_USER.format(
                            normalized_goal=normalized.normalized_goal,
                            clarifications=clarifications_str,
                            evidence=evidence_block,
                        ),
                    ),
                ],
            ),
            SpecOutput,
        )
        return result
    except Exception as exc:
        raise PlanningError(
            code="SPEC_GENERATION_FAILED",
            message=f"Spec generation failed: {exc}",
            stage="spec",
        ) from exc


def spec_to_context(spec: ProductSpec | None) -> str:
    """Render a compact, human-readable spec summary for the planner prompt.

    Deterministic and bounded — used to ground task generation in the spec without
    dumping raw JSON. Returns an empty string when there is no spec.
    """
    if spec is None:
        return ""

    lines: list[str] = []
    lines.append(f"Problem: {spec.problem_statement}")
    if spec.target_users:
        lines.append(f"Target users: {', '.join(spec.target_users)}")
    if spec.core_user_flows:
        lines.append("Core flows:")
        lines.extend(f"- {f}" for f in spec.core_user_flows)
    if spec.features:
        lines.append("Features (priority):")
        lines.extend(f"- [{f.priority}] {f.name}: {f.description}" for f in spec.features)
    if spec.data_model:
        lines.append("Data model:")
        for e in spec.data_model:
            fields = ", ".join(f"{fld.name}: {fld.type}" for fld in e.fields)
            lines.append(f"- {e.name} ({fields})")
    if spec.api_contract:
        lines.append("API contract:")
        lines.extend(f"- {a.method} {a.path}: {a.description}" for a in spec.api_contract)
    if spec.tech_stack:
        lines.append(
            "Tech stack: "
            + ", ".join(spec.tech_stack.languages)
            + (f" | frontend: {spec.tech_stack.frontend}" if spec.tech_stack.frontend else "")
            + (f" | backend: {spec.tech_stack.backend}" if spec.tech_stack.backend else "")
            + (f" | db: {spec.tech_stack.database}" if spec.tech_stack.database else "")
        )
    if spec.non_goals:
        lines.append("Non-goals (do NOT build): " + "; ".join(spec.non_goals))
    if spec.mvp_scope:
        lines.append(f"MVP scope: {spec.mvp_scope}")
    return "\n".join(lines)


__all__ = ["run_spec_generator", "spec_to_context"]
