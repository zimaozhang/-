"""Runtime tool-call result types — provider-neutral and provenance-bearing.

These models carry the outcome of a tool invocation at the domain layer,
decoupled from wire-level ``ToolCall``/``ToolDefinition`` primitives in ``ai/``.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class Evidence(BaseModel):
    """A retrieved knowledge chunk with provenance metadata."""

    source_id: str | None = None
    chunk_id: str | None = None
    title: str | None = None
    url: str | None = None
    text: str = ""
    license: str | None = None

    model_config = {"extra": "forbid"}


class ToolResult(BaseModel):
    """The outcome of a single tool invocation."""

    tool_call_id: str = ""
    name: str
    status: Literal["ok", "error", "unavailable"]
    output: dict[str, Any] | str | None = None
    error: str | None = None
    evidence: list[Evidence] = Field(default_factory=list)

    model_config = {"extra": "forbid"}
