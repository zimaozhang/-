"""Tests for FakeAIProvider — determinism, scenarios, no network."""

import pytest

from src.ai.errors import (
    AIAuthenticationError,
    AIConnectionError,
    AIRateLimitError,
    AITimeoutError,
)
from src.ai.fake import FakeAIProvider
from src.ai.models import AIRequest, Message, MessageRole
from src.ai.testing import FakeScenario


@pytest.fixture
def provider() -> FakeAIProvider:
    return FakeAIProvider()


@pytest.fixture
def ai_request() -> AIRequest:
    return AIRequest(messages=[Message(role=MessageRole.USER, content="Hello")])


class TestFakeScenarios:
    async def test_valid_text(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.VALID_TEXT)
        resp = await provider.generate(ai_request)
        assert "plain text" in resp.content.lower()

    async def test_valid_structured(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.VALID_STRUCTURED)
        resp = await provider.generate(ai_request)
        assert "temperature" in resp.content

    async def test_markdown_fenced_json(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.MARKDOWN_FENCED_JSON)
        resp = await provider.generate(ai_request)
        assert resp.content.startswith("```json")

    async def test_invalid_json(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.INVALID_JSON)
        resp = await provider.generate(ai_request)
        assert "temperature" in resp.content  # malformed but present

    async def test_wrong_schema(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.VALID_JSON_WRONG_SCHEMA)
        resp = await provider.generate(ai_request)
        assert '"hot"' in resp.content

    async def test_empty_response(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.EMPTY_RESPONSE)
        resp = await provider.generate(ai_request)
        assert resp.content == ""

    async def test_timeout(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.TIMEOUT)
        with pytest.raises(AITimeoutError, match="Simulated"):
            await provider.generate(ai_request)

    async def test_connection_failure(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.CONNECTION_FAILURE)
        with pytest.raises(AIConnectionError, match="Simulated"):
            await provider.generate(ai_request)

    async def test_rate_limit(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.RATE_LIMIT)
        with pytest.raises(AIRateLimitError, match="Simulated"):
            await provider.generate(ai_request)

    async def test_auth_failure(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.AUTH_FAILURE)
        with pytest.raises(AIAuthenticationError, match="Simulated"):
            await provider.generate(ai_request)

    async def test_transient_then_success(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.TRANSIENT_THEN_SUCCESS)
        # First call raises, second succeeds
        with pytest.raises(AITimeoutError):
            await provider.generate(ai_request)
        resp = await provider.generate(ai_request)
        assert resp.content  # success

    async def test_retry_exhaustion(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.RETRY_EXHAUSTION)
        # Each call raises — retry handler deals with it
        for _ in range(3):
            with pytest.raises(AITimeoutError, match="Simulated"):
                await provider.generate(ai_request)

    async def test_repair_failure(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.REPAIR_FAILURE)
        resp = await provider.generate(ai_request)
        # Returns invalid JSON
        assert "temperature" in resp.content

    async def test_repair_success(self, provider, ai_request) -> None:
        provider.set_scenario(FakeScenario.REPAIR_SUCCESS)
        resp = await provider.generate(ai_request)
        # Returns invalid JSON — repair will handle it
        assert resp.content


class TestFakeProviderBehavior:
    async def test_deterministic_behavior(self, provider) -> None:
        provider.set_scenario(FakeScenario.VALID_TEXT)
        resp1 = await provider.generate(AIRequest(messages=[Message(role=MessageRole.USER, content="X")]))
        provider.set_scenario(FakeScenario.VALID_TEXT)
        resp2 = await provider.generate(AIRequest(messages=[Message(role=MessageRole.USER, content="X")]))
        assert resp1.content == resp2.content

    async def test_call_count(self, provider, ai_request) -> None:
        assert provider.call_count == 0
        await provider.generate(ai_request)
        assert provider.call_count == 1
        await provider.generate(ai_request)
        assert provider.call_count == 2

    async def test_default_scenario(self, provider, ai_request) -> None:
        # No scenario set — should default to VALID_TEXT equivalent
        resp = await provider.generate(ai_request)
        assert resp.content is not None

    async def test_scenario_queue(self, provider, ai_request) -> None:
        provider.add_scenario(FakeScenario.TIMEOUT, FakeScenario.VALID_TEXT)
        with pytest.raises(AITimeoutError):
            await provider.generate(ai_request)
        resp = await provider.generate(ai_request)
        assert "plain text" in resp.content.lower()

    async def test_capabilities(self, provider) -> None:
        caps = provider.capabilities
        assert caps.model == "fake-model"
        assert caps.supports_json_schema is True
        assert caps.supports_json_object is True

    async def test_close_noop(self, provider) -> None:
        await provider.close()  # Does nothing, but doesn't crash


class TestFakeToolCalls:
    async def test_tool_call_turn(self, provider, ai_request) -> None:
        provider.add_tool_call("search_knowledge", {"query": "react"})
        resp = await provider.generate(ai_request)
        assert resp.tool_calls is not None
        assert resp.tool_calls[0].name == "search_knowledge"
        assert resp.tool_calls[0].arguments == {"query": "react"}
        assert resp.finish_reason == "tool_calls"

    async def test_text_and_tool_calls_interleave_in_order(self, provider) -> None:
        req = AIRequest(messages=[Message(role=MessageRole.USER, content="x")])
        provider.add_custom_contents("first")
        provider.add_tool_call("search_knowledge", {"query": "x"})
        provider.add_custom_contents("third")
        r1 = await provider.generate(req)
        r2 = await provider.generate(req)
        r3 = await provider.generate(req)
        assert r1.content == "first"
        assert r2.tool_calls is not None
        assert r3.content == "third"
