"""Deterministic FakeAIProvider for tests and local development.

Never performs network I/O. Configured via named scenarios.
Each call consumes the next scenario; tests must set scenarios explicitly.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from pydantic import BaseModel

from .errors import (
    AIAuthenticationError,
    AIConnectionError,
    AIRateLimitError,
    AITimeoutError,
)
from .models import AIRequest, AIResponse, ProviderCapabilities, TokenUsage, ToolCall
from .provider import AIProvider
from .testing import (
    FENCED_WEATHER_JSON,
    INVALID_JSON_RESPONSE,
    VALID_WEATHER_JSON,
    WRONG_SCHEMA_JSON,
    FakeScenario,
)


class FakeAIProvider(AIProvider):
    """Deterministic provider driven by a scenario queue.

    Usage::

        provider = FakeAIProvider()
        provider.set_scenario(FakeScenario.VALID_STRUCTURED)
        response = await provider.generate(request)
    """

    def __init__(self, default_model: str = "fake-model") -> None:
        self._scenarios: list[FakeScenario] = []
        self._call_count = 0
        self._default_model = default_model
        self._custom_contents: list[str | list[ToolCall]] = []
        self._tool_call_seq = 0

    def _next_call_id(self) -> str:
        self._tool_call_seq += 1
        return f"call_{self._tool_call_seq}"

    def set_scenario(self, *scenarios: FakeScenario) -> None:
        """Replace the scenario queue with the given scenarios."""
        self._scenarios = list(scenarios)

    def set_custom_content(self, content: str) -> None:
        """Queue custom response content for the next generate() call."""
        self._custom_contents.append(content)

    def add_custom_contents(self, *contents: str) -> None:
        """Queue multiple custom response contents."""
        self._custom_contents.extend(contents)

    def add_tool_call(self, name: str, arguments: dict | None = None) -> None:
        """Queue a single tool-call turn for the next generate() call."""
        self._custom_contents.append(
            [ToolCall(id=self._next_call_id(), name=name, arguments=arguments or {})]
        )

    def add_tool_calls(self, calls: list[tuple[str, dict]]) -> None:
        """Queue a multi-tool-call turn for the next generate() call."""
        self._custom_contents.append(
            [
                ToolCall(id=self._next_call_id(), name=name, arguments=arguments or {})
                for name, arguments in calls
            ]
        )

    def add_scenario(self, *scenarios: FakeScenario) -> None:
        """Append scenarios to the queue."""
        self._scenarios.extend(scenarios)

    @property
    def call_count(self) -> int:
        return self._call_count

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            supports_json_schema=True,
            supports_json_object=True,
            model=self._default_model,
        )

    def _next_scenario(self) -> FakeScenario:
        if not self._scenarios:
            return FakeScenario.VALID_TEXT
        return self._scenarios.pop(0)

    def _make_response(self, content: str = VALID_WEATHER_JSON) -> AIResponse:
        return AIResponse(
            content=content,
            model=self._default_model,
            finish_reason="stop",
            usage=TokenUsage(input_tokens=10, output_tokens=5, total_tokens=15),
        )

    def _make_tool_call_response(self, calls: list[ToolCall]) -> AIResponse:
        return AIResponse(
            content="",
            model=self._default_model,
            finish_reason="tool_calls",
            usage=TokenUsage(input_tokens=10, output_tokens=5, total_tokens=15),
            tool_calls=calls,
        )

    async def generate(self, request: AIRequest) -> AIResponse:
        self._call_count += 1

        # Custom content queue takes absolute priority over any scenario
        if self._custom_contents:
            item = self._custom_contents.pop(0)
            if isinstance(item, list):
                return self._make_tool_call_response(item)
            return self._make_response(item)

        scenario = self._next_scenario()

        if scenario == FakeScenario.VALID_TEXT:
            return self._make_response("This is a plain text response.")
        elif scenario == FakeScenario.VALID_STRUCTURED:
            return self._make_response(VALID_WEATHER_JSON)
        elif scenario == FakeScenario.MARKDOWN_FENCED_JSON:
            return self._make_response(FENCED_WEATHER_JSON)
        elif scenario == FakeScenario.INVALID_JSON:
            return self._make_response(INVALID_JSON_RESPONSE)
        elif scenario == FakeScenario.VALID_JSON_WRONG_SCHEMA:
            return self._make_response(WRONG_SCHEMA_JSON)
        elif scenario == FakeScenario.EMPTY_RESPONSE:
            return self._make_response("")
        elif scenario == FakeScenario.MISSING_ASSISTANT:
            return self._make_response("")  # treated as empty
        elif scenario == FakeScenario.TIMEOUT:
            raise AITimeoutError(message="Simulated timeout")
        elif scenario == FakeScenario.CONNECTION_FAILURE:
            raise AIConnectionError(message="Simulated connection failure")
        elif scenario == FakeScenario.RATE_LIMIT:
            raise AIRateLimitError(message="Simulated rate limit")
        elif scenario == FakeScenario.AUTH_FAILURE:
            raise AIAuthenticationError(message="Simulated auth failure")
        elif scenario == FakeScenario.TRANSIENT_THEN_SUCCESS:
            self._scenarios.insert(0, FakeScenario.VALID_STRUCTURED)
            raise AITimeoutError(message="Simulated transient timeout")
        elif scenario == FakeScenario.RETRY_EXHAUSTION:
            # Re-queue so it keeps failing on every call
            self._scenarios.insert(0, FakeScenario.RETRY_EXHAUSTION)
            raise AITimeoutError(message="Simulated retry exhaustion")
        elif scenario == FakeScenario.REPAIR_FAILURE:
            return self._make_response(INVALID_JSON_RESPONSE)
        elif scenario == FakeScenario.REPAIR_SUCCESS:
            return self._make_response(INVALID_JSON_RESPONSE)
        else:
            return self._make_response(VALID_WEATHER_JSON)

    async def generate_structured(
        self,
        request,
        output_model: type[BaseModel],
    ) -> BaseModel:
        from .structured import generate_structured

        return await generate_structured(self, request, output_model)

    async def generate_stream(self, request: AIRequest) -> AsyncIterator[str]:
        self._call_count += 1
        scenario = self._next_scenario()

        if scenario == FakeScenario.TIMEOUT:
            raise AITimeoutError(message="Simulated stream timeout")

        content = "This is a streamed response."
        if scenario == FakeScenario.VALID_STRUCTURED:
            content = VALID_WEATHER_JSON

        for word in content.split():
            yield word + " "

    async def close(self) -> None:
        pass
