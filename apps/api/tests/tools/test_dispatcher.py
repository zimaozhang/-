"""Tests for ToolDispatcher (deterministic tool dispatch)."""

from src.tools.dispatcher import ToolDispatcher
from src.tools.search_knowledge import build_search_tool


def _make_dispatcher() -> ToolDispatcher:
    async def _retriever(query, topic="", top_k=4):
        return [{"source_id": "s1", "chunk_id": "c1", "title": "T", "url": "u", "text": "body"}]

    return ToolDispatcher([build_search_tool(_retriever)])


class TestToolDispatcher:
    def test_to_definitions(self) -> None:
        dispatcher = _make_dispatcher()
        definitions = dispatcher.to_definitions()
        assert len(definitions) == 1
        assert definitions[0].name == "search_knowledge"

    async def test_dispatch_unknown_tool(self) -> None:
        dispatcher = _make_dispatcher()
        result = await dispatcher.dispatch("nope", {})
        assert result.status == "error"
        assert "unknown_tool" in result.error

    async def test_dispatch_ok(self) -> None:
        dispatcher = _make_dispatcher()
        result = await dispatcher.dispatch("search_knowledge", {"query": "react"})
        assert result.status == "ok"
        assert result.name == "search_knowledge"
        assert len(result.evidence) == 1

    async def test_dispatch_assigns_tool_call_id(self) -> None:
        dispatcher = _make_dispatcher()
        result = await dispatcher.dispatch("search_knowledge", {"query": "react"}, tool_call_id="call_9")
        assert result.tool_call_id == "call_9"

    def test_is_side_effect_false_for_search(self) -> None:
        dispatcher = _make_dispatcher()
        assert dispatcher.is_side_effect("search_knowledge") is False
