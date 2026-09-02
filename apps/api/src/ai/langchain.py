"""LangChain ``BaseChatModel`` adapter over the provider-neutral ``AIProvider``.

Why this exists: LangGraph's prebuilt agent (``create_react_agent``) and
``ToolNode`` operate on LangChain message types (``AIMessage`` / ``ToolMessage``)
and a LangChain ``BaseChatModel``. Our provider abstraction is deliberately
provider-neutral (``Message`` / ``ToolCall`` / ``AIResponse``).

This adapter is the single translation seam between the two worlds:

- real calls still go through ``OpenAICompatibleProvider`` (httpx),
- tests still use ``FakeAIProvider`` (deterministic, offline),
- only the *agent tool loop* needs this adapter — the structured-output stages
  (normalize / planner / critic / finalizer) keep using ``provider.generate_structured``.

The model never executes tools; it only proposes tool calls. ``create_react_agent``'s
``ToolNode`` is what actually executes them — exactly the division this project teaches.
"""

from __future__ import annotations

import asyncio
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.outputs import ChatGeneration, ChatResult

from .models import (
    AIRequest,
    AIResponse,
    Message,
    MessageRole,
    ToolCall,
    ToolDefinition,
)
from .provider import AIProvider


class DoneAIChatModel(BaseChatModel):
    """A LangChain chat model that delegates to a provider-neutral ``AIProvider``.

    Only the conversational tool-calling path is supported (``generate``). Structured
    output is intentionally out of scope — the workflow's structured stages call
    ``provider.generate_structured`` directly.
    """

    def __init__(self, provider: AIProvider, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._provider = provider
        self._bound_tools: list[Any] | None = None

    @property
    def _llm_type(self) -> str:
        return "doneai"

    def bind_tools(self, tools: Any, *, tool_choice: str | None = None, **kwargs: Any) -> Any:
        """Bind tools for ``create_react_agent``.

        ``langchain-core`` 1.x makes ``bind_tools`` abstract; we implement it by
        remembering the raw tools (so ``_agenerate`` can serialize them into
        provider-neutral ``ToolDefinition``) and forwarding them through ``bind``
        so the ``RunnableBinding`` passes them into ``_agenerate`` as a kwarg.
        """
        self._bound_tools = list(tools)
        if tool_choice:
            kwargs["tool_choice"] = tool_choice
        return self.bind(tools=tools, **kwargs)

    # ── Sync entry point (unused in our async stack; satisfies the abstract method) ──

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        return asyncio.run(self._agenerate(messages, stop=stop, run_manager=run_manager, **kwargs))

    # ── Async entry point (the path LangGraph's ainvoke actually uses) ──

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        tools = self._extract_tools(kwargs.get("tools") or self._bound_tools)
        request = AIRequest(
            messages=[self._to_ai_message(m) for m in messages],
            tools=tools or None,
        )
        response = await self._provider.generate(request)
        return self._to_chat_result(response)

    # ── Tool (de)serialization ──────────────────────────────────────────

    def _extract_tools(self, tools: Any) -> list[ToolDefinition] | None:
        if not tools:
            return None
        definitions: list[ToolDefinition] = []
        for tool in tools:
            definition = self._serialize_tool(tool)
            if definition is not None:
                definitions.append(definition)
        return definitions or None

    @staticmethod
    def _serialize_tool(tool: Any) -> ToolDefinition | None:
        """Serialize a LangChain tool into a provider-neutral ``ToolDefinition``."""
        name = getattr(tool, "name", None)
        description = getattr(tool, "description", "") or ""

        if name is None:
            if isinstance(tool, dict):
                name = tool.get("name", "")
                description = tool.get("description", "")
                parameters = tool.get("parameters") or tool.get("args_schema") or {}
                if isinstance(parameters, type):
                    parameters = parameters.model_json_schema()
                return ToolDefinition(name=name, description=description, parameters=parameters)
            return None

        parameters: dict[str, Any] = {"type": "object", "properties": {}}
        args_schema = getattr(tool, "args_schema", None)
        if args_schema is not None:
            if isinstance(args_schema, dict):
                parameters = args_schema
            else:
                schema_fn = getattr(args_schema, "model_json_schema", None)
                if schema_fn is not None:
                    parameters = schema_fn()
        return ToolDefinition(name=name, description=description, parameters=parameters)

    # ── Message translation (LangChain → provider-neutral) ─────────────

    def _to_ai_message(self, message: BaseMessage) -> Message:
        content = self._content_to_str(message.content)

        if isinstance(message, SystemMessage):
            return Message(role=MessageRole.SYSTEM, content=content)
        if isinstance(message, HumanMessage):
            return Message(role=MessageRole.USER, content=content)
        if isinstance(message, AIMessage):
            tool_calls = [
                self._extract_tool_call(tc) for tc in (message.tool_calls or [])
            ] or None
            return Message(
                role=MessageRole.ASSISTANT,
                content=content,
                tool_calls=tool_calls,
            )
        if isinstance(message, ToolMessage):
            return Message(
                role=MessageRole.TOOL,
                content=content,
                tool_call_id=message.tool_call_id or "",
                name=message.name,
            )
        raise ValueError(f"Unsupported message type: {type(message).__name__}")

    @staticmethod
    def _extract_tool_call(tool_call: Any) -> ToolCall:
        if isinstance(tool_call, dict):
            return ToolCall(
                id=tool_call.get("id") or "",
                name=tool_call.get("name") or "",
                arguments=tool_call.get("args") or {},
            )
        return ToolCall(
            id=getattr(tool_call, "id", "") or "",
            name=getattr(tool_call, "name", "") or "",
            arguments=getattr(tool_call, "args", {}) or {},
        )

    @staticmethod
    def _content_to_str(content: Any) -> str:
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for block in content:
                if isinstance(block, dict):
                    parts.append(block.get("text", "") or "")
                else:
                    parts.append(str(block))
            return "".join(parts)
        return str(content)

    # ── Response translation (provider-neutral → LangChain) ─────────────

    @staticmethod
    def _to_chat_result(response: AIResponse) -> ChatResult:
        tool_calls = [
            {"name": tc.name, "args": tc.arguments, "id": tc.id}
            for tc in (response.tool_calls or [])
        ]
        message = AIMessage(content=response.content, tool_calls=tool_calls)
        return ChatResult(generations=[ChatGeneration(message=message)])


__all__ = ["DoneAIChatModel"]
