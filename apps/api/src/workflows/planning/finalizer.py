"""Plan finalizer — one bounded AI call, addresses critic findings."""


from ...ai import AIProvider, Message, MessageRole, StructuredAIRequest
from .context import get_planning_context
from .errors import PlanningError
from .models import CriticOutput, DraftPlan, FinalizerOutput
from .prompts import FINALIZER_SYSTEM, FINALIZER_USER


async def run_finalizer(
    goal: str,
    draft: DraftPlan,
    critic_findings: CriticOutput,
    provider: AIProvider,
) -> FinalizerOutput:
    """Fix issues identified by the critic and produce a corrected plan."""
    context = get_planning_context()
    plan_json = draft.model_dump_json(indent=2)
    findings_json = critic_findings.model_dump_json(indent=2)

    # Check for unresolved critical findings
    critical = [f for f in critic_findings.findings if f.severity == "critical"]
    if critical:
        # Only fail if the finalizer cannot address them — we try anyway
        pass

    try:
        result = await provider.generate_structured(
            StructuredAIRequest(
                messages=[
                    Message(role=MessageRole.SYSTEM, content=FINALIZER_SYSTEM.format(context=context)),
                    Message(role=MessageRole.USER, content=FINALIZER_USER.format(
                        goal=goal, plan_json=plan_json, findings_json=findings_json,
                    )),
                ],
            ),
            FinalizerOutput,
        )
        return result
    except Exception as exc:
        raise PlanningError(
            code="FINALIZATION_FAILED",
            message=f"Plan finalization failed: {exc}",
            stage="finalizer",
        ) from exc
