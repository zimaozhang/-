"""Tests for provider-neutral AI models."""

import pytest

from src.ai.models import (
    AIRequest,
    AIResponse,
    Message,
    MessageRole,
    StructuredAIRequest,
    TokenUsage,
    ToolCall,
    ToolDefinition,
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


class TestToolCall:
    def test_minimal_tool_call(self) -> None:
        tc = ToolCall(id="call_1", name="search_knowledge")
        assert tc.id == "call_1"
        assert tc.name == "search_knowledge"
        assert tc.arguments == {}

    def test_with_arguments(self) -> None:
        tc = ToolCall(id="call_1", name="search_knowledge", arguments={"query": "react"})
        assert tc.arguments == {"query": "react"}


class TestToolDefinition:
    def test_definition(self) -> None:
        td = ToolDefinition(name="search", description="d", parameters={"type": "object"})
        assert td.name == "search"
        assert td.description == "d"
        assert td.parameters == {"type": "object"}


class TestMessageToolRoles:
    def test_tool_role_requires_tool_call_id(self) -> None:
        with pytest.raises(ValueError, match="tool_call_id"):
            Message(role=MessageRole.TOOL, content="result")

    def test_tool_role_allows_empty_content(self) -> None:
        m = Message(role=MessageRole.TOOL, content="", tool_call_id="call_1", name="search")
        assert m.role == MessageRole.TOOL
        assert m.tool_call_id == "call_1"

    def test_assistant_with_tool_calls_allows_empty_content(self) -> None:
        m = Message(
            role=MessageRole.ASSISTANT,
            content="",
            tool_calls=[ToolCall(id="call_1", name="search_knowledge")],
        )
        assert m.tool_calls is not None
        assert m.tool_calls[0].name == "search_knowledge"


class TestAIRequestTools:
    def test_with_tools(self) -> None:
        req = AIRequest(
            messages=[Message(role=MessageRole.USER, content="Hi")],
            tools=[ToolDefinition(name="search", description="d", parameters={})],
        )
        assert req.tools is not None
        assert len(req.tools) == 1


class TestAIResponseToolCalls:
    def test_with_tool_calls(self) -> None:
        resp = AIResponse(
            content="",
            model="test",
            tool_calls=[ToolCall(id="c1", name="search")],
        )
        assert resp.tool_calls is not None
        assert resp.tool_calls[0].name == "search"
