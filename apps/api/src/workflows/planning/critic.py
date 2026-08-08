"""Plan critic — one bounded AI call, does NOT modify the plan."""


from ...ai import AIProvider, Message, MessageRole, StructuredAIRequest
from .errors import PlanningError
from .models import CriticOutput, DraftPlan
from .prompts import CRITIC_SYSTEM, CRITIC_USER


async def run_critic(
    goal: str,
    draft: DraftPlan,
    provider: AIProvider,
) -> CriticOutput:
    """Review a draft plan and produce structured findings."""
    plan_json = draft.model_dump_json(indent=2)

    try:
        result = await provider.generate_structured(
            StructuredAIRequest(
                messages=[
                    Message(role=MessageRole.SYSTEM, content=CRITIC_SYSTEM),
                    Message(role=MessageRole.USER, content=CRITIC_USER.format(goal=goal, plan_json=plan_json)),
                ],
            ),
            CriticOutput,
        )
        return result
    except Exception as exc:
        raise PlanningError(
            code="CRITIC_FAILED",
            message=f"Plan critique failed: {exc}",
            stage="critic",
        ) from exc
