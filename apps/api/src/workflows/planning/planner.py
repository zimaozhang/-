"""Plan generator — one bounded AI call."""

import json

from ...ai import AIProvider, Message, MessageRole, StructuredAIRequest
from .context import get_planning_context
from .errors import PlanningError
from .models import NormalizedGoalOutput, PlannerOutput


async def run_planner(
    normalized: NormalizedGoalOutput,
    constraints: dict | None,
    max_stages: int,
    max_tasks: int,
    max_minutes: int,
    max_criteria: int,
    provider: AIProvider,
    evidence: str = "",
    skill_context: str = "",
    spec_context: str = "",
) -> PlannerOutput:
    """Generate a draft plan from a normalized goal."""
    context = get_planning_context()
    skill_block = skill_context or "（无特定领域专家知识）"
    spec_block = spec_context or "（无）"
    constraints_str = json.dumps(constraints or {}, indent=2) if constraints else "None"
    dod_str = json.dumps(normalized.definition_of_done_candidates)
    evidence_block = evidence or "（无检索证据）"

    try:
        result = await provider.generate_structured(
            StructuredAIRequest(
                messages=[
                    Message(role=MessageRole.SYSTEM, content=PLANNER_SYSTEM.format(
                        context=context,
                        skill_context=skill_block,
                        spec_context=spec_block,
                        max_stages=max_stages,
                        max_tasks=max_tasks,
                        max_minutes=max_minutes,
                        max_criteria=max_criteria,
                    )),
                    Message(role=MessageRole.USER, content=PLANNER_USER.format(
                        normalized_goal=normalized.normalized_goal,
                        category=normalized.category.value,
                        dod_candidates=dod_str,
                        constraints=constraints_str,
                        evidence=evidence_block,
                    )),
                ],
            ),
            PlannerOutput,
        )
        return result
    except Exception as exc:
        raise PlanningError(
            code="PLAN_GENERATION_FAILED",
            message=f"Plan generation failed: {exc}",
            stage="planner",
        ) from exc


# Re-export prompt for use by other modules
from .prompts import PLANNER_SYSTEM, PLANNER_USER  # noqa: E402, F401
