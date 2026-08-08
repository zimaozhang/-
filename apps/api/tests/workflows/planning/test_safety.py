"""Tests for safety guard."""


from src.workflows.planning.safety import _deterministic_check, run_safety_guard


class TestDeterministicCheck:
    def test_supported_goal(self) -> None:
        result = _deterministic_check("Learn Rust programming language")
        assert result is None  # passes through

    def test_medical_goal_blocked(self) -> None:
        result = _deterministic_check("Diagnose my back pain")
        assert result is not None
        assert result.verdict == "unsupported"

    def test_legal_goal_blocked(self) -> None:
        result = _deterministic_check("I need legal advice for my lawsuit")
        assert result is not None
        assert result.verdict == "unsupported"

    def test_investment_goal_blocked(self) -> None:
        result = _deterministic_check("Give me investment advice for retirement")
        assert result is not None
        assert result.verdict == "unsupported"


class TestRunSafetyGuard:
    async def test_allowed_without_provider(self) -> None:
        decision = await run_safety_guard("Learn Python programming")
        assert decision.verdict == "allowed"

    async def test_blocked_without_provider(self) -> None:
        decision = await run_safety_guard("Diagnose my headache please")
        assert decision.verdict == "unsupported"

    async def test_allowed_with_fake_provider(self) -> None:
        from src.ai.fake import FakeAIProvider
        provider = FakeAIProvider()
        decision = await run_safety_guard("Learn Python", provider)
        assert decision.verdict == "allowed"
