"""Goal normalizer — one bounded AI call."""

import json

from ...ai import AIProvider, Message, MessageRole, StructuredAIRequest
from .context import get_planning_context
from .errors import PlanningError
from .models import NormalizedGoalOutput
from .prompts import NORMALIZER_SYSTEM, NORMALIZER_USER


async def run_normalizer(
    goal: str,
    constraints: dict | None,
    provider: AIProvider,
) -> NormalizedGoalOutput:
    """Normalize a user goal into structured format."""
    constraints_str = json.dumps(constraints or {}, indent=2) if constraints else "None"
    context = get_planning_context()

    try:
        result = await provider.generate_structured(
            StructuredAIRequest(
                messages=[
                    Message(role=MessageRole.SYSTEM, content=NORMALIZER_SYSTEM.format(context=context)),
                    Message(role=MessageRole.USER, content=NORMALIZER_USER.format(goal=goal, constraints=constraints_str)),
                ],
            ),
            NormalizedGoalOutput,
        )
        return result
    except Exception as exc:
        raise PlanningError(
            code="NORMALIZATION_FAILED",
            message=f"Goal normalization failed: {exc}",
            stage="normalizer",
        ) from exc
