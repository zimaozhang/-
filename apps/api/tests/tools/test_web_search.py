"""Tests for the web_search tool and the Tavily HTTP client's normalizer."""

from src.tools.tavily import TavilyWebSearch
from src.tools.web_search import build_web_search_tool, web_search


class TestWebSearch:
    async def test_unavailable_without_search_fn(self) -> None:
        result = await web_search("react")
        assert result.status == "unavailable"
        assert result.error == "web_search_unavailable"
        assert result.evidence == []

    async def test_ok_with_search_fn(self) -> None:
        async def fake_search(query, max_results=5):
            return [
                {
                    "source_id": "react.dev",
                    "title": "React",
                    "url": "https://react.dev",
                    "text": "A JavaScript library",
                },
            ]

        result = await web_search("react", _search_fn=fake_search)
        assert result.status == "ok"
        assert len(result.evidence) == 1
        assert result.evidence[0].source_id == "react.dev"
        assert result.evidence[0].title == "React"
        assert result.evidence[0].url == "https://react.dev"


class TestBuildWebSearchTool:
    async def test_tool_spec_shape(self) -> None:
        tool = build_web_search_tool(search_fn=None)
        assert tool.name == "web_search"
        assert tool.mode == "llm"
        definition = tool.to_definition()
        assert definition.name == "web_search"
        assert definition.parameters == tool.parameters


class TestTavilyNormalizeResponse:
    def test_normalizes_tavily_results(self) -> None:
        data = {
            "query": "python",
            "results": [
                {
                    "title": "Python.org",
                    "url": "https://www.python.org/about/",
                    "content": "Python is a programming language.",
                    "score": 0.99,
                },
                {
                    "title": "No content",
                    "url": "https://example.com",
                    "raw_content": "raw body",
                },
            ],
        }
        normalized = TavilyWebSearch._normalize_response(data)
        assert len(normalized) == 2
        assert normalized[0]["source_id"] == "www.python.org"
        assert normalized[0]["title"] == "Python.org"
        assert normalized[0]["url"] == "https://www.python.org/about/"
        assert normalized[0]["text"] == "Python is a programming language."
        assert normalized[1]["text"] == "raw body"

    def test_normalizes_empty_results(self) -> None:
        assert TavilyWebSearch._normalize_response({}) == []
