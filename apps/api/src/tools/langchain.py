"""Convert provider-neutral ``ToolSpec`` into LangChain ``StructuredTool``.

LangGraph's ``ToolNode`` (used by ``create_react_agent``) executes LangChain tools
and turns each return value into a ``ToolMessage``. This module bridges our
``ToolSpec`` (JSON Schema + async handler) to that world:

- the args schema is derived from ``ToolSpec.parameters`` (a flat JSON Schema),
- the handler is wrapped so its return value is serialized to a JSON string,
  which the agent node parses back into a ``ToolResult`` to recover evidence.
"""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field, create_model

from .runtime import ToolResult
from .tool_spec import ToolSpec

_TYPE_MAP: dict[str, type] = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
}


def json_schema_to_model(schema: dict[str, Any], model_name: str = "ToolArgs") -> type[BaseModel]:
    """Build a flat Pydantic model from a flat JSON Schema (string/int/array fields)."""
    properties: dict[str, Any] = schema.get("properties", {})
    required: set[str] = set(schema.get("required", []))
    fields: dict[str, Any] = {}

    for name, prop in properties.items():
        ptype = prop.get("type", "string")
        description = prop.get("description", "")

        if ptype == "array":
            item_type = prop.get("items", {}).get("type", "string")
            field_type: Any = list[_TYPE_MAP.get(item_type, str)]
            default: Any = []
        else:
            field_type = _TYPE_MAP.get(ptype, str)
            default = prop.get("default", "" if ptype == "string" else 0)

        if name in required:
            fields[name] = (field_type, Field(description=description))
        else:
            fields[name] = (field_type, Field(default=default, description=description))

    return create_model(model_name, **fields)


def _stringify(result: Any) -> str:
    """Serialize a tool return into a stable JSON string for the ToolMessage."""
    if isinstance(result, ToolResult):
        return result.model_dump_json()
    if isinstance(result, str):
        return result
    return json.dumps(result, ensure_ascii=False, default=str)


def to_langchain_tool(spec: ToolSpec) -> StructuredTool:
    """Wrap a ``ToolSpec`` as a LangChain ``StructuredTool``."""
    args_schema = json_schema_to_model(spec.parameters, f"{spec.name.title()}Args")

    async def _call(**kwargs: Any) -> str:
        result = await spec.handler(**kwargs)
        return _stringify(result)

    return StructuredTool.from_function(
        coroutine=_call,
        name=spec.name,
        description=spec.description,
        args_schema=args_schema,
        infer_schema=False,
    )


__all__ = ["json_schema_to_model", "to_langchain_tool"]
