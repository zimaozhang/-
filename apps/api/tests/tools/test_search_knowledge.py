"""Tests for the search_knowledge retrieval tool."""

from src.tools.runtime import Evidence, ToolResult
from src.tools.search_knowledge import (
    build_context_from_results,
    build_search_tool,
    search_knowledge,
)


class TestSearchKnowledge:
    async def test_unavailable_without_retriever(self) -> None:
        result = await search_knowledge("react")
        assert result.status == "unavailable"
        assert result.error == "retriever_unavailable"
        assert result.evidence == []

    async def test_ok_with_retriever(self) -> None:
        async def fake_retriever(query, topic="", top_k=4):
            return [
                {
                    "source_id": "s1",
                    "chunk_id": "c1",
                    "title": "React",
                    "url": "https://react.dev",
                    "text": "hello",
                },
            ]

        result = await search_knowledge("react", _retriever=fake_retriever)
        assert result.status == "ok"
        assert len(result.evidence) == 1
        assert result.evidence[0].source_id == "s1"
        assert result.evidence[0].title == "React"


class TestBuildSearchTool:
    async def test_tool_spec_shape(self) -> None:
        tool = build_search_tool(retriever=None)
        assert tool.name == "search_knowledge"
        assert tool.mode == "llm"
        definition = tool.to_definition()
        assert definition.name == "search_knowledge"
        assert definition.parameters == tool.parameters


class TestBuildContextFromResults:
    def test_flattens_evidence(self) -> None:
        results = [
            ToolResult(
                name="search_knowledge",
                status="ok",
                evidence=[Evidence(source_id="s1", chunk_id="c1", title="React", url="https://r", text="intro")],
            ),
            ToolResult(name="search_knowledge", status="unavailable", error="retriever_unavailable"),
        ]
        ctx = build_context_from_results(results)
        assert "intro" in ctx
        assert "s1#c1" in ctx
        assert "retriever_unavailable" not in ctx
