"""Tests for OpenAICompatibleProvider using httpx.MockTransport."""


import httpx
import pytest

from src.ai.compatible import OpenAICompatibleProvider, _build_payload, _parse_chat_response
from src.ai.errors import (
    AIAuthenticationError,
    AIAuthorizationError,
    AIConnectionError,
    AIInvalidRequestError,
    AIInvalidResponseError,
    AIRateLimitError,
    AITimeoutError,
    AIUnavailableError,
)
from src.ai.models import AIRequest, Message, MessageRole, ToolDefinition


def _make_response_json(content: str = "Hello", model: str = "test-model") -> dict:
    return {
        "id": "req-123",
        "model": model,
        "choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }


def _mock_client(status: int = 200, body: dict | None = None) -> httpx.AsyncClient:
    def handler(request):
        return httpx.Response(status_code=status, json=body or _make_response_json())

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def _provider(**kwargs) -> OpenAICompatibleProvider:
    defaults = {
        "base_url": "https://api.test.com/v1",
        "api_key": "test-key",
        "model": "test-model",
        "timeout_seconds": 10,
        "connect_timeout_seconds": 5,
    }
    defaults.update(kwargs)
    defaults.setdefault("client", _mock_client())
    return OpenAICompatibleProvider(**defaults)


class TestBuildPayload:
    def test_minimal_payload(self) -> None:
        req = AIRequest(messages=[Message(role=MessageRole.USER, content="Hi")])
        payload = _build_payload(req, "gpt-4o", supports_json_schema=True, supports_json_object=True)
        assert payload["model"] == "gpt-4o"
        assert len(payload["messages"]) == 1

    def test_payload_with_json_schema(self) -> None:
        req = AIRequest(
            messages=[Message(role=MessageRole.USER, content="Hi")],
            json_schema={"type": "object", "properties": {}},
        )
        payload = _build_payload(req, "gpt-4o", supports_json_schema=True, supports_json_object=False)
        assert "response_format" in payload
        assert payload["response_format"]["type"] == "json_schema"

    def test_payload_with_json_object_mode(self) -> None:
        req = AIRequest(
            messages=[Message(role=MessageRole.USER, content="Hi")],
            json_mode=True,
        )
        payload = _build_payload(req, "gpt-4o", supports_json_schema=False, supports_json_object=True)
        assert payload["response_format"]["type"] == "json_object"

    def test_payload_with_max_tokens(self) -> None:
        req = AIRequest(
            messages=[Message(role=MessageRole.USER, content="Hi")],
            max_tokens=100,
            temperature=0.5,
        )
        payload = _build_payload(req, "gpt-4o", supports_json_schema=False, supports_json_object=False)
        assert payload["max_tokens"] == 100
        assert payload["temperature"] == 0.5

    def test_payload_with_tools(self) -> None:
        req = AIRequest(
            messages=[Message(role=MessageRole.USER, content="Hi")],
            tools=[ToolDefinition(name="search_knowledge", description="d", parameters={"type": "object"})],
        )
        payload = _build_payload(req, "gpt-4o", supports_json_schema=True, supports_json_object=True)
        assert "tools" in payload
        assert payload["tools"][0]["type"] == "function"
        assert payload["tools"][0]["function"]["name"] == "search_knowledge"

    def test_payload_serializes_tool_message(self) -> None:
        req = AIRequest(
            messages=[
                Message(role=MessageRole.TOOL, content="{}", tool_call_id="call_1", name="search"),
            ],
        )
        payload = _build_payload(req, "gpt-4o", supports_json_schema=True, supports_json_object=True)
        m = payload["messages"][0]
        assert m["role"] == "tool"
        assert m["tool_call_id"] == "call_1"
        assert m["name"] == "search"


class TestParseChatResponse:
    def test_valid_response(self) -> None:
        resp = _parse_chat_response(_make_response_json("Hello world"))
        assert resp.content == "Hello world"
        assert resp.model == "test-model"
        assert resp.finish_reason == "stop"
        assert resp.provider_request_id == "req-123"
        assert resp.usage is not None
        assert resp.usage.total_tokens == 15

    def test_missing_usage(self) -> None:
        data = _make_response_json("Hi")
        del data["usage"]
        resp = _parse_chat_response(data)
        assert resp.usage is None

    def test_empty_choices_raises(self) -> None:
        with pytest.raises(AIInvalidResponseError, match="no choices"):
            _parse_chat_response({"choices": []})

    def test_missing_message_raises(self) -> None:
        with pytest.raises(AIInvalidResponseError, match="no message"):
            _parse_chat_response({"choices": [{}]})

    def test_missing_content_raises(self) -> None:
        with pytest.raises(AIInvalidResponseError, match="no content"):
            _parse_chat_response({"choices": [{"message": {"role": "assistant"}}]})

    def test_parse_tool_calls(self) -> None:
        data = _make_response_json("")
        data["choices"][0]["message"] = {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "search", "arguments": '{"query": "react"}'},
                },
            ],
        }
        resp = _parse_chat_response(data)
        assert resp.content == ""
        assert resp.tool_calls is not None
        assert resp.tool_calls[0].name == "search"
        assert resp.tool_calls[0].arguments == {"query": "react"}


class TestErrorMapping:
    @pytest.mark.parametrize(
        "status,error_cls,retryable",
        [
            (401, AIAuthenticationError, False),
            (403, AIAuthorizationError, False),
            (429, AIRateLimitError, True),
            (400, AIInvalidRequestError, False),
            (502, AIUnavailableError, True),
            (503, AIUnavailableError, True),
            (504, AIUnavailableError, True),
        ],
    )
    async def test_http_error_response(self, status, error_cls, retryable) -> None:
        body = {"error": {"message": "test error"}}
        provider = _provider(client=_mock_client(status=status, body=body))
        req = AIRequest(messages=[Message(role=MessageRole.USER, content="Hi")])
        with pytest.raises(error_cls) as exc:
            await provider.generate(req)
        assert exc.value.retryable == retryable

    async def test_timeout_mapped(self) -> None:
        def handler(request):
            raise httpx.TimeoutException("timeout")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        provider = _provider(client=client)
        req = AIRequest(messages=[Message(role=MessageRole.USER, content="Hi")])
        with pytest.raises(AITimeoutError):
            await provider.generate(req)

    async def test_connect_error_mapped(self) -> None:
        def handler(request):
            raise httpx.ConnectError("connection refused")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        provider = _provider(client=client)
        req = AIRequest(messages=[Message(role=MessageRole.USER, content="Hi")])
        with pytest.raises(AIConnectionError):
            await provider.generate(req)


class TestProviderProperties:
    def test_capabilities(self) -> None:
        provider = _provider()
        caps = provider.capabilities
        assert caps.supports_json_schema is True
        assert caps.supports_json_object is True
        assert caps.model == "test-model"

    def test_repr_excludes_api_key(self) -> None:
        provider = _provider(api_key="sk-secret-abc")
        r = repr(provider)
        assert "sk-secret" not in r
        assert "test-model" in r

    async def test_close(self) -> None:
        provider = _provider()
        await provider.close()
