"""Tests for provider-neutral AI models."""

import pytest

from src.ai.models import (
    AIRequest,
    AIResponse,
    Message,
    MessageRole,
    StructuredAIRequest,
    TokenUsage,
)


class TestMessage:
    def test_valid_message(self) -> None:
        m = Message(role=MessageRole.USER, content="Hello")
        assert m.role == MessageRole.USER
        assert m.content == "Hello"

    def test_empty_content_raises(self) -> None:
        with pytest.raises(ValueError, match="must not be empty"):
            Message(role=MessageRole.USER, content="")

    def test_system_role(self) -> None:
        m = Message(role=MessageRole.SYSTEM, content="Instructions")
        assert m.role == MessageRole.SYSTEM


class TestAIRequest:
    def test_minimal_request(self) -> None:
        req = AIRequest(messages=[Message(role=MessageRole.USER, content="Hello")])
        assert len(req.messages) == 1
        assert req.json_mode is False

    def test_with_json_schema(self) -> None:
        req = AIRequest(
            messages=[Message(role=MessageRole.USER, content="Hello")],
            json_schema={"type": "object"},
        )
        assert req.json_schema == {"type": "object"}


class TestStructuredAIRequest:
    def test_carries_output_model(self) -> None:
        from src.ai.testing import WeatherOutput

        req = StructuredAIRequest(
            messages=[Message(role=MessageRole.USER, content="Weather?")],
            output_model=WeatherOutput,
        )
        assert req.output_model is WeatherOutput


class TestAIResponse:
    def test_basic_response(self) -> None:
        resp = AIResponse(content="Hello", model="test")
        assert resp.content == "Hello"
        assert resp.model == "test"

    def test_with_usage(self) -> None:
        usage = TokenUsage(input_tokens=10, output_tokens=5, total_tokens=15)
        resp = AIResponse(content="Hi", model="test", usage=usage)
        assert resp.usage is not None
        assert resp.usage.total_tokens == 15
