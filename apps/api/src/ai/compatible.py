"""OpenAI-compatible HTTP provider via httpx.AsyncClient.

No OpenAI SDK dependency. Direct HTTP integration keeps provider-specific
types from leaking into domain code.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from .errors import (
    AIAuthenticationError,
    AIAuthorizationError,
    AIConnectionError,
    AIInvalidRequestError,
    AIInvalidResponseError,
    AIProviderError,
    AIRateLimitError,
    AITimeoutError,
    AIUnavailableError,
)
from .models import (
    AIRequest,
    AIResponse,
    Message,
    MessageRole,
    ProviderCapabilities,
    TokenUsage,
    ToolCall,
)
from .provider import AIProvider


def _message_to_dict(m: Message) -> dict[str, Any]:
    """Serialize a neutral Message into the OpenAI-compatible wire shape."""
    if m.role == MessageRole.TOOL:
        d: dict[str, Any] = {
            "role": m.role.value,
            "tool_call_id": m.tool_call_id,
            "content": m.content or "",
        }
        if m.name is not None:
            d["name"] = m.name
        return d

    d = {"role": m.role.value, "content": m.content or None}
    if m.tool_calls:
        d["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.name,
                    "arguments": json.dumps(tc.arguments),
                },
            }
            for tc in m.tool_calls
        ]
    return d


def _build_payload(
    request: AIRequest, model: str, supports_json_schema: bool, supports_json_object: bool
) -> dict[str, Any]:
    """Build the JSON body for a chat completions request."""
    messages = [_message_to_dict(m) for m in request.messages]
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
    }
    if request.max_tokens is not None:
        payload["max_tokens"] = request.max_tokens
    if request.temperature is not None:
        payload["temperature"] = request.temperature
    if request.tools:
        payload["tools"] = [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            }
            for t in request.tools
        ]

    if request.json_schema and supports_json_schema:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": "response",
                "schema": request.json_schema,
            },
        }
    elif request.json_mode and supports_json_object:
        payload["response_format"] = {"type": "json_object"}

    return payload


def _extract_usage(data: dict[str, Any]) -> TokenUsage | None:
    usage_data = data.get("usage")
    if not usage_data:
        return None
    return TokenUsage(
        input_tokens=usage_data.get("prompt_tokens", 0),
        output_tokens=usage_data.get("completion_tokens", 0),
        total_tokens=usage_data.get("total_tokens", 0),
    )


def _map_status_to_error(status: int, body: dict[str, Any] | None) -> AIProviderError:
    """Map an HTTP status code to a typed provider error."""
    error_msg = ""
    if body and "error" in body:
        error_msg = body["error"].get("message", "")
    if status == 401:
        return AIAuthenticationError(message=error_msg or "Invalid API key")
    elif status == 403:
        return AIAuthorizationError(message=error_msg or "Insufficient permissions")
    elif status == 429:
        return AIRateLimitError(message=error_msg or "Rate limited")
    elif status in (502, 503, 504):
        return AIUnavailableError(message=error_msg or f"Provider unavailable (HTTP {status})", status_code=status)
    elif status == 400:
        return AIInvalidRequestError(message=error_msg or "Invalid request")
    else:
        return AIInvalidResponseError(message=f"Unexpected HTTP {status}: {error_msg}")


class OpenAICompatibleProvider(AIProvider):
    """AI provider that speaks the OpenAI chat completions protocol over HTTP."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout_seconds: float = 120,
        connect_timeout_seconds: float = 10,
        supports_json_schema: bool = True,
        supports_json_object: bool = True,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout = timeout_seconds
        self._connect_timeout = connect_timeout_seconds
        self._supports_json_schema = supports_json_schema
        self._supports_json_object = supports_json_object
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_seconds, connect=connect_timeout_seconds),
            headers={"Authorization": f"Bearer {api_key}"},
        )

    def __repr__(self) -> str:
        return (
            f"OpenAICompatibleProvider(base_url={self._base_url!r}, model={self._model!r})"
        )

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            supports_json_schema=self._supports_json_schema,
            supports_json_object=self._supports_json_object,
            model=self._model,
        )

    async def generate(self, request: AIRequest) -> AIResponse:
        payload = _build_payload(
            request, self._model, self._supports_json_schema, self._supports_json_object
        )
        url = f"{self._base_url}/chat/completions"

        try:
            response = await self._client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            raise AITimeoutError(message="Request timed out") from exc
        except httpx.ConnectError as exc:
            raise AIConnectionError(message="Connection failed") from exc

        if response.status_code != 200:
            body = None
            try:
                body = response.json()
            except Exception:
                pass
            raise _map_status_to_error(response.status_code, body)

        data = response.json()
        return _parse_chat_response(data)

    async def generate_structured(self, request, output_model):
        # Delegate to the structured-output service — imported here to avoid circular imports
        from .structured import generate_structured

        return await generate_structured(self, request, output_model)

    async def generate_stream(self, request: AIRequest) -> AsyncIterator[str]:
        payload = _build_payload(
            request, self._model, self._supports_json_schema, self._supports_json_object
        )
        payload["stream"] = True
        url = f"{self._base_url}/chat/completions"

        try:
            async with self._client.stream("POST", url, json=payload) as response:
                if response.status_code != 200:
                    body = None
                    try:
                        body = await response.aread()
                        body = json.loads(body)
                    except Exception:
                        pass
                    raise _map_status_to_error(response.status_code, body)

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue
        except httpx.TimeoutException as exc:
            raise AITimeoutError(message="Stream timed out") from exc
        except httpx.ConnectError as exc:
            raise AIConnectionError(message="Connection failed during stream") from exc

    async def close(self) -> None:
        await self._client.aclose()


def _parse_tool_calls(message: dict[str, Any]) -> list[ToolCall]:
    """Parse the tool_calls array from an assistant message."""
    calls: list[ToolCall] = []
    for raw in message.get("tool_calls") or []:
        fn = raw.get("function") or {}
        arguments: dict[str, Any] = {}
        raw_args = fn.get("arguments")
        if isinstance(raw_args, str):
            try:
                arguments = json.loads(raw_args) if raw_args else {}
            except json.JSONDecodeError:
                arguments = {}
        elif isinstance(raw_args, dict):
            arguments = raw_args
        calls.append(
            ToolCall(
                id=raw.get("id") or "",
                name=fn.get("name") or "",
                arguments=arguments,
            )
        )
    return calls


def _parse_chat_response(data: dict[str, Any]) -> AIResponse:
    """Parse an OpenAI-compatible chat completion response."""
    choices = data.get("choices", [])
    if not choices:
        raise AIInvalidResponseError(message="Response contains no choices")

    message = choices[0].get("message")
    if not message:
        raise AIInvalidResponseError(message="Response choice has no message")

    content = message.get("content")
    tool_calls = _parse_tool_calls(message)
    if content is None and not tool_calls:
        raise AIInvalidResponseError(message="Response message has no content")

    return AIResponse(
        content=str(content) if content is not None else "",
        model=data.get("model", "unknown"),
        finish_reason=choices[0].get("finish_reason"),
        usage=_extract_usage(data),
        provider_request_id=data.get("id"),
        tool_calls=tool_calls or None,
    )
