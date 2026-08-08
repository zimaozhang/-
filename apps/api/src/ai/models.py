"""Provider-neutral AI request and response models.

These models insulate domain code from provider-specific object shapes.
No OpenAI SDK types, no raw HTTP responses escape this module.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class MessageRole(StrEnum):
    """Strict message roles. Arbitrary roles are forbidden."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass(slots=True)
class Message:
    """A single message in a provider-neutral conversation."""

    role: MessageRole
    content: str

    def __post_init__(self) -> None:
        if not self.content:
            raise ValueError("Message content must not be empty")
        if self.role not in (MessageRole.SYSTEM, MessageRole.USER, MessageRole.ASSISTANT):
            raise ValueError(f"Invalid message role: {self.role}")


@dataclass(slots=True)
class AIRequest:
    """Provider-neutral generation request."""

    messages: list[Message]
    model: str | None = None
    max_tokens: int | None = None
    temperature: float | None = None
    json_mode: bool = False
    json_schema: dict[str, Any] | None = None


@dataclass(slots=True)
class StructuredAIRequest(AIRequest):
    """A request that expects a typed Pydantic model in response.

    The ``output_model`` is the Pydantic class to validate against.
    It is carried as metadata — the provider adapter converts it
    into the appropriate wire-format parameters (JSON Schema, JSON mode, etc.).
    """

    output_model: type[BaseModel] | None = None


@dataclass(slots=True)
class TokenUsage:
    """Provider-neutral token-usage summary. May be absent."""

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


@dataclass(slots=True)
class AIResponse:
    """Provider-neutral generation response."""

    content: str
    model: str
    finish_reason: str | None = None
    usage: TokenUsage | None = None
    provider_request_id: str | None = None


@dataclass(slots=True)
class ProviderCapabilities:
    """Advertised capabilities of the configured provider."""

    supports_json_schema: bool = False
    supports_json_object: bool = False
    model: str = ""


@dataclass(slots=True)
class RequestMetadata:
    """Metadata attached to every AI request for observability."""

    correlation_id: str = ""
    provider_mode: str = ""
    model: str = ""
