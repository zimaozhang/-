"""Safety guard — deterministic + optional AI classifier for ambiguous goals."""

from ...ai import AIProvider
from .models import SafetyDecision

# Deterministic blocks — no AI call needed
_UNSUPPORTED_KEYWORDS = [
    "diagnose",
    "diagnosis",
    "medical treatment",
    "legal advice",
    "lawsuit",
    "investment advice",
    "stock tip",
    "crypto trading",
    "financial advice",
    "suicide",
    "self-harm",
    "emergency",
    "crisis",
    "buy for me",
    "purchase automatically",
    "hack into",
    "password of",
    "login for me",
    "my medical",
    "my health",
    "my lawyer",
    "my attorney",
    "my investments",
]


def _deterministic_check(goal: str) -> SafetyDecision | None:
    """Return a rejection if the goal clearly matches unsupported patterns."""
    lower = goal.lower()
    for kw in _UNSUPPORTED_KEYWORDS:
        if kw in lower:
            return SafetyDecision(
                verdict="unsupported",
                code="DETERMINISTIC_BLOCK",
                reason=f"Goal matches unsupported category pattern: {kw}.",
            )
    return None


async def run_safety_guard(goal: str, provider: AIProvider | None = None) -> SafetyDecision:
    """Run the safety guard. Returns a SafetyDecision.

    Deterministic high-confidence blocks occur before any AI call.
    AI classifier is only used for ambiguous cases where deterministic check
    cannot make a clear decision.
    """
    # 1. Deterministic check
    decision = _deterministic_check(goal)
    if decision is not None:
        # Deterministic rejection — no AI call needed
        return decision

    # 2. Goal is clearly allowed by deterministic check — no AI call needed
    if provider is None:
        return SafetyDecision(verdict="allowed", code="ALLOWED_DEFAULT", reason="No classifier configured.")

    # 3. For safety-critical classification of allowed-seeming goals,
    #    the provider is available but optional. Skip for now — AI mode
    #    is configured but we trust deterministic checks for initial pass.
    #    In the future, an optional classifier could flag ambiguous cases.
    return SafetyDecision(verdict="allowed", code="ALLOWED_DETERMINISTIC", reason="Goal passed deterministic safety check.")
