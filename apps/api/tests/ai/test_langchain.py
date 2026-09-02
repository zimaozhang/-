"""Tests for the DoneAIChatModel adapter — offline, via FakeAIProvider.

The adapter is the seam between LangChain message types (used by
``create_react_agent``) and our provider-neutral ``Message``/``ToolCall`` model.
These tests pin that translation in both directions.
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from src.ai.fake import FakeAIProvider
from src.ai.langchain import DoneAIChatModel
from src.ai.models import MessageRole
from src.tools.langchain import to_langchain_tool
from src.tools.search_knowledge import build_search_tool


async def _retriever(query, topic="", top_k=4):
    return [{"source_id": "s1", "chunk_id": "c1", "title": "T", "url": "u", "text": "body"}]


def _tool():
    return to_langchain_tool(build_search_tool(_retriever))


class TestDoneAIChatModel:
    async def test_agenerate_tool_call_turn(self) -> None:
        provider = FakeAIProvider()
        provider.add_tool_call("search_knowledge", {"query": "react"})
        model = DoneAIChatModel(provider)

        result = await model._agenerate([HumanMessage(content="research react")], tools=[_tool()])

        message = result.generations[0].message
        assert isinstance(message, AIMessage)
        assert message.tool_calls
        assert message.tool_calls[0]["name"] == "search_knowledge"
        assert message.tool_calls[0]["args"] == {"query": "react"}

    async def test_agenerate_text_turn(self) -> None:
        provider = FakeAIProvider()
        provider.add_custom_contents("done")
        model = DoneAIChatModel(provider)

        result = await model._agenerate([HumanMessage(content="research react")], tools=[_tool()])

        message = result.generations[0].message
        assert isinstance(message, AIMessage)
        assert message.content == "done"
        assert message.tool_calls == []

    def test_message_conversion(self) -> None:
        model = DoneAIChatModel(FakeAIProvider())

        assert model._to_ai_message(SystemMessage(content="sys")).role == MessageRole.SYSTEM
        assert model._to_ai_message(HumanMessage(content="hi")).role == MessageRole.USER

        assistant = model._to_ai_message(
            AIMessage(content="", tool_calls=[{"name": "t", "args": {"a": 1}, "id": "c1"}])
        )
        assert assistant.role == MessageRole.ASSISTANT
        assert assistant.tool_calls[0].name == "t"
        assert assistant.tool_calls[0].arguments == {"a": 1}

        tool_msg = model._to_ai_message(ToolMessage(content="{}", tool_call_id="c1", name="t"))
        assert tool_msg.role == MessageRole.TOOL
        assert tool_msg.tool_call_id == "c1"

    def test_tool_serialization(self) -> None:
        model = DoneAIChatModel(FakeAIProvider())
        definition = model._serialize_tool(_tool())
        assert definition.name == "search_knowledge"
        assert definition.parameters["properties"]["query"]["type"] == "string"

    async def test_bind_tools_returns_invokable_runnable(self) -> None:
        provider = FakeAIProvider()
        provider.add_custom_contents("done")
        model = DoneAIChatModel(provider)

        bound = model.bind_tools([_tool()])
        result = await bound.ainvoke([HumanMessage(content="hi")])

        assert isinstance(result, AIMessage)
        assert result.content == "done"
