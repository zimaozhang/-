"""Provider-neutral structured output with one bounded repair attempt.

Flow:
1. Build the request with JSON Schema / JSON mode instructions.
2. Call the provider.
3. Extract candidate JSON from the response.
4. Parse and validate against the target Pydantic model.
5. On failure, attempt exactly one repair (if enabled).
6. Return the typed model or raise AIStructuredOutputError.
"""

from __future__ import annotations

import json
import re
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from .errors import AIStructuredOutputError
from .logging import (
    log_repair_attempted,
    log_repair_failed,
    log_repair_succeeded,
    log_structured_validation_failed,
)
from .models import AIRequest, Message, MessageRole, StructuredAIRequest

# Matches a single markdown fenced JSON block: ```json ... ```
_FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?```", re.DOTALL)

# Maximum number of distinct JSON candidates to consider before rejecting as ambiguous
_MAX_CANDIDATES = 2


def _build_structured_request(
    request: StructuredAIRequest,
    output_model: type[BaseModel],
    supports_json_schema: bool,
    supports_json_object: bool,
) -> AIRequest:
    """Build the provider request with structured-output instructions."""
    json_schema = None
    json_mode = False
    if supports_json_schema and request.json_schema is None:
        json_schema = output_model.model_json_schema()
    elif supports_json_object:
        json_mode = True

    messages = list(request.messages)
    if not supports_json_schema and not supports_json_object:
        # Fallback: add strict JSON instructions to the system message
        schema_json = json.dumps(output_model.model_json_schema())
        instruction = (
            "You must respond with a single JSON object that matches this schema. "
            "Do not include any text outside the JSON object. "
            f"Schema: {schema_json}"
        )
        messages.insert(0, Message(role=MessageRole.SYSTEM, content=instruction))

    return AIRequest(
        messages=messages,
        model=request.model,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
        json_mode=json_mode,
        json_schema=json_schema,
    )


def _extract_json_candidates(text: str) -> list[str]:
    """Extract JSON candidates from a response string.

    Handles:
    - Pure JSON object / array
    - Single markdown-fenced JSON block
    - Leading/trailing whitespace

    Does NOT use greedy regex to extract arbitrary braces from prose.
    If the text is ambiguous (multiple JSON blocks), returns all candidates
    so the caller can reject.
    """
    if not text or not text.strip():
        return []

    stripped = text.strip()

    # Try direct parse first — if it's pure JSON, return it
    if stripped.startswith("{") or stripped.startswith("["):
        return [stripped]

    # Look for fenced blocks
    matches = _FENCE_RE.findall(text)
    if matches:
        candidates = [m.strip() for m in matches if m.strip()]
        if len(candidates) > _MAX_CANDIDATES:
            return candidates  # ambiguous — let caller reject
        return candidates

    # No clear JSON found
    return []


def _build_repair_request(
    invalid_json: str,
    validation_errors: list[dict[str, str]],
    target_schema: dict,
) -> AIRequest:
    """Build a repair request containing only safe metadata."""
    errors_text = "\n".join(
        f"- {e.get('field', '?')}: {e.get('message', 'unknown')}" for e in validation_errors[:10]
    )
    schema_text = json.dumps(target_schema)

    return AIRequest(
        messages=[
            Message(
                role=MessageRole.SYSTEM,
                content=(
                    "Your previous response was not valid JSON matching the required schema. "
                    "Return ONLY a valid JSON object that matches this schema. "
                    "Do not include explanations, markdown fences, or any other text.\n\n"
                    f"Schema:\n{schema_text}"
                ),
            ),
            Message(
                role=MessageRole.USER,
                content=(
                    f"The following output was invalid:\n\n{invalid_json[:2000]}\n\n"
                    f"Validation errors:\n{errors_text}\n\n"
                    "Return the corrected JSON object only."
                ),
            ),
        ],
        model=None,
        json_mode=True,
    )


async def generate_structured(
    provider,
    request: StructuredAIRequest,
    output_model: type[BaseModel],
    *,
    allow_repair: bool = True,
) -> BaseModel:
    """Generate a response and validate it as a Pydantic model.

    On JSON parsing or validation failure, attempts exactly one repair
    if *allow_repair* is True. The repair is separate from transport retries.
    """
    caps = provider.capabilities
    ai_req = _build_structured_request(
        request, output_model, caps.supports_json_schema, caps.supports_json_object
    )

    correlation_id = uuid4().hex[:12]

    # Attempt 1: normal structured output
    response = await provider.generate(ai_req)
    result, parse_error = _parse_and_validate(response.content, output_model)

    if result is not None:
        return result

    # Attempt 2: repair (if enabled)
    if not allow_repair:
        log_structured_validation_failed(correlation_id, 1)
        raise AIStructuredOutputError(message="Structured output validation failed and repair is disabled")

    log_repair_attempted(correlation_id)
    validation_errors = []
    if parse_error:
        validation_errors = [{"field": "root", "message": parse_error}]

    repair_req = _build_repair_request(
        response.content,
        validation_errors,
        output_model.model_json_schema(),
    )
    repair_req.model = request.model

    try:
        repair_response = await provider.generate(repair_req)
    except Exception as exc:
        log_repair_failed(correlation_id, f"Repair request failed: {exc}")
        raise AIStructuredOutputError(message="Repair request failed") from exc

    result2, parse_error2 = _parse_and_validate(repair_response.content, output_model)
    if result2 is not None:
        log_repair_succeeded(correlation_id)
        return result2

    log_repair_failed(correlation_id, parse_error2 or "Schema validation failed after repair")
    raise AIStructuredOutputError(
        message="Structured output validation failed after one repair attempt"
    )


def _parse_and_validate(
    content: str, output_model: type[BaseModel]
) -> tuple[BaseModel | None, str | None]:
    """Try to parse JSON and validate against the model.

    Returns (model, None) on success, or (None, error_message) on failure.
    """
    candidates = _extract_json_candidates(content)

    if len(candidates) > _MAX_CANDIDATES:
        return None, f"Ambiguous response: {len(candidates)} JSON candidates found"

    if not candidates:
        return None, "No JSON found in response"

    candidate = candidates[0]

    try:
        data = json.loads(candidate)
    except json.JSONDecodeError as exc:
        return None, f"JSON parse error: {exc}"

    try:
        validated = output_model.model_validate(data)
        return validated, None
    except ValidationError as exc:
        error_count = len(exc.errors())
        error_summary = [
            {"field": ".".join(str(loc) for loc in e["loc"]), "message": e["msg"]}
            for e in exc.errors()[:5]
        ]
        return None, f"Validation failed ({error_count} errors): {error_summary}"
