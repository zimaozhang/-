"""Test utilities and shared scenario objects for AI provider tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class WeatherOutput(BaseModel):
    """Small test model for structured-output tests."""

    temperature: float = Field(description="Temperature in Celsius")
    condition: str = Field(description="Weather condition")


class PersonOutput(BaseModel):
    """Small test model for structured-output tests — array-compatible."""

    name: str
    age: int


class FakeScenario(StrEnum):
    """Named scenarios supported by FakeAIProvider."""

    VALID_TEXT = "valid_text"
    VALID_STRUCTURED = "valid_structured"
    MARKDOWN_FENCED_JSON = "markdown_fenced_json"
    INVALID_JSON = "invalid_json"
    VALID_JSON_WRONG_SCHEMA = "valid_json_wrong_schema"
    EMPTY_RESPONSE = "empty_response"
    MISSING_ASSISTANT = "missing_assistant"
    TIMEOUT = "timeout"
    CONNECTION_FAILURE = "connection_failure"
    RATE_LIMIT = "rate_limit"
    AUTH_FAILURE = "auth_failure"
    TRANSIENT_THEN_SUCCESS = "transient_then_success"
    RETRY_EXHAUSTION = "retry_exhaustion"
    REPAIR_SUCCESS = "repair_success"
    REPAIR_FAILURE = "repair_failure"


# Pre-computed valid responses keyed by scenario
VALID_WEATHER_JSON = '{"temperature": 22.5, "condition": "sunny"}'
VALID_PERSON_JSON = '[{"name": "Alice", "age": 30}]'
FENCED_WEATHER_JSON = '```json\n{"temperature": 22.5, "condition": "sunny"}\n```'
INVALID_JSON_RESPONSE = '{temperature: 22.5, condition: "sunny"'
WRONG_SCHEMA_JSON = '{"temperature": "hot", "condition": "sunny"}'
REPAIR_FIX_JSON = '{"temperature": 22.5, "condition": "sunny"}'


@dataclass
class FakeResponse:
    status_code: int = 200
    body: dict[str, Any] | None = None
    headers: dict[str, str] = field(default_factory=dict)

    @staticmethod
    def ok(content: str) -> FakeResponse:
        return FakeResponse(
            status_code=200,
            body={
                "choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                "model": "fake-model",
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            },
        )

    @staticmethod
    def structured(content: str) -> FakeResponse:
        return FakeResponse.ok(content)

    @staticmethod
    def error(status: int, code: str, message: str = "") -> FakeResponse:
        return FakeResponse(status_code=status, body={"error": {"code": code, "message": message or code}})


def make_mock_transport(responses: list[FakeResponse]):
    """Build an httpx.MockTransport from a list of FakeResponses.

    Each call pops the first response from the list.
    """
    from httpx import MockTransport, Response

    queue = list(responses)

    def handler(request):
        if not queue:
            return Response(500, json={"error": "no more mock responses"})
        fr = queue.pop(0)
        return Response(
            status_code=fr.status_code,
            json=fr.body,
            headers=fr.headers,
        )

    return MockTransport(handler)
