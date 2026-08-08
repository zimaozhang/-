"""Tests for structured output — JSON extraction, parsing, validation, repair."""

import pytest

from src.ai.errors import AIStructuredOutputError
from src.ai.models import AIRequest, AIResponse, Message, MessageRole, StructuredAIRequest
from src.ai.structured import (
    _extract_json_candidates,
    _parse_and_validate,
    generate_structured,
)
from src.ai.testing import (
    FENCED_WEATHER_JSON,
    INVALID_JSON_RESPONSE,
    VALID_WEATHER_JSON,
    WRONG_SCHEMA_JSON,
    WeatherOutput,
)


class DummyProvider:
    """Minimal fake provider for testing the structured output layer."""

    def __init__(self, response_content: str = VALID_WEATHER_JSON) -> None:
        self.response_content = response_content
        self.calls: list[AIRequest] = []

    @property
    def capabilities(self):
        from src.ai.models import ProviderCapabilities

        return ProviderCapabilities(
            supports_json_schema=True,
            supports_json_object=True,
            model="test",
        )

    async def generate(self, request: AIRequest) -> AIResponse:
        self.calls.append(request)
        return AIResponse(content=self.response_content, model="test")

    async def generate_structured(self, request, output_model):
        return await generate_structured(self, request, output_model)


class TestExtractJson:
    def test_pure_json_object(self) -> None:
        candidates = _extract_json_candidates('{"a": 1}')
        assert candidates == ['{"a": 1}']

    def test_pure_json_array(self) -> None:
        candidates = _extract_json_candidates('[{"a": 1}]')
        assert candidates == ['[{"a": 1}]']

    def test_fenced_json(self) -> None:
        candidates = _extract_json_candidates(FENCED_WEATHER_JSON)
        assert len(candidates) == 1
        assert '"temperature"' in candidates[0]

    def test_whitespace_stripped(self) -> None:
        candidates = _extract_json_candidates('  \n  {"a": 1}  \n')
        assert candidates == ['{"a": 1}']

    def test_empty_returns_empty(self) -> None:
        assert _extract_json_candidates("") == []
        assert _extract_json_candidates("   ") == []

    def test_ambiguous_multiple_blocks(self) -> None:
        text = '```json\n{"a":1}\n```\n```json\n{"b":2}\n```'
        candidates = _extract_json_candidates(text)
        assert len(candidates) == 2


class TestParseAndValidate:
    def test_valid_json_matches_model(self) -> None:
        result, error = _parse_and_validate(VALID_WEATHER_JSON, WeatherOutput)
        assert result is not None
        assert error is None
        assert result.temperature == 22.5
        assert result.condition == "sunny"

    def test_invalid_json_returns_error(self) -> None:
        result, error = _parse_and_validate(INVALID_JSON_RESPONSE, WeatherOutput)
        assert result is None
        assert error is not None
        assert "JSON parse error" in error

    def test_wrong_schema_returns_error(self) -> None:
        result, error = _parse_and_validate(WRONG_SCHEMA_JSON, WeatherOutput)
        assert result is None
        assert error is not None
        assert "Validation failed" in error

    def test_no_candidates(self) -> None:
        result, error = _parse_and_validate("just prose", WeatherOutput)
        assert result is None
        assert "No JSON" in error


class TestGenerateStructured:
    async def test_valid_structured_output(self) -> None:
        provider = DummyProvider(VALID_WEATHER_JSON)
        req = StructuredAIRequest(
            messages=[Message(role=MessageRole.USER, content="Weather?")],
            output_model=WeatherOutput,
        )
        result = await generate_structured(provider, req, WeatherOutput)
        assert isinstance(result, WeatherOutput)
        assert result.temperature == 22.5
        assert result.condition == "sunny"

    async def test_fenced_json_accepted(self) -> None:
        provider = DummyProvider(FENCED_WEATHER_JSON)
        req = StructuredAIRequest(
            messages=[Message(role=MessageRole.USER, content="Weather?")],
            output_model=WeatherOutput,
        )
        result = await generate_structured(provider, req, WeatherOutput)
        assert isinstance(result, WeatherOutput)

    async def test_repair_disabled_raises(self) -> None:
        provider = DummyProvider(INVALID_JSON_RESPONSE)
        req = StructuredAIRequest(
            messages=[Message(role=MessageRole.USER, content="X")],
            output_model=WeatherOutput,
        )
        with pytest.raises(AIStructuredOutputError):
            await generate_structured(provider, req, WeatherOutput, allow_repair=False)

    async def test_repair_success(self) -> None:
        """Provider returns invalid JSON, then repair returns valid JSON."""
        provider = DummyProvider(INVALID_JSON_RESPONSE)
        # Store the original to simulate repair
        original_content = INVALID_JSON_RESPONSE
        self._repair_called = False

        async def generate(request):
            if not self._repair_called:
                self._repair_called = True
                return AIResponse(content=original_content, model="test")
            return AIResponse(content=VALID_WEATHER_JSON, model="test")

        provider.generate = generate
        req = StructuredAIRequest(
            messages=[Message(role=MessageRole.USER, content="X")],
            output_model=WeatherOutput,
        )
        result = await generate_structured(provider, req, WeatherOutput, allow_repair=True)
        assert isinstance(result, WeatherOutput)
        assert result.temperature == 22.5

    async def test_repair_still_invalid_raises(self) -> None:
        provider = DummyProvider(INVALID_JSON_RESPONSE)
        req = StructuredAIRequest(
            messages=[Message(role=MessageRole.USER, content="X")],
            output_model=WeatherOutput,
        )
        with pytest.raises(AIStructuredOutputError):
            await generate_structured(provider, req, WeatherOutput, allow_repair=True)

    async def test_repair_only_once(self) -> None:
        calls = [0]

        async def always_invalid(request):
            calls[0] += 1
            return AIResponse(content=INVALID_JSON_RESPONSE, model="test")

        provider = DummyProvider()
        provider.generate = always_invalid
        req = StructuredAIRequest(
            messages=[Message(role=MessageRole.USER, content="X")],
            output_model=WeatherOutput,
        )
        with pytest.raises(AIStructuredOutputError):
            await generate_structured(provider, req, WeatherOutput, allow_repair=True)
        # Exactly 2 calls: original + 1 repair
        assert calls[0] == 2


class TestFallbackToJsonInstructions:
    async def test_fallback_adds_instruction(self) -> None:
        """When neither JSON schema nor JSON object is supported, adds instruction."""
        from src.ai.models import ProviderCapabilities

        provider = DummyProvider(VALID_WEATHER_JSON)
        provider._caps = ProviderCapabilities(
            supports_json_schema=False,
            supports_json_object=False,
            model="test",
        )

        @property
        def caps(self):
            return self._caps

        type(provider).capabilities = caps

        req = StructuredAIRequest(
            messages=[Message(role=MessageRole.USER, content="Weather?")],
            output_model=WeatherOutput,
        )
        result = await generate_structured(provider, req, WeatherOutput)
        assert isinstance(result, WeatherOutput)
