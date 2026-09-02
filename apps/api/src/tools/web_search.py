"""联网搜索工具：把搜索服务的网页结果变成带溯源证据。

与 ``search_knowledge``（本地 RAG）对称：走同一条 ``ToolSpec`` → ``StructuredTool``
管线，agent 在运行时自主决定调用，返回带 ``Evidence``（title/url/text）的
``ToolResult``。工具层不碰网络，只调注入的 ``_search_fn`` 回调，测试全离线。
"""

from __future__ import annotations

from typing import Any

from .runtime import Evidence, ToolResult

DEFAULT_MAX_RESULTS = 5

WEB_SEARCH_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {
            "type": "string",
            "description": "联网搜索查询（自然语言，可含具体技术点/事实）",
        },
        "max_results": {
            "type": "integer",
            "description": "期望返回的结果数，默认 5",
            "default": DEFAULT_MAX_RESULTS,
        },
    },
    "required": ["query"],
}


async def web_search(
    query: str,
    max_results: int = DEFAULT_MAX_RESULTS,
    *,
    _search_fn=None,
) -> ToolResult:
    """执行一次联网搜索，返回带溯源信息的网页证据列表。

    ``_search_fn`` 注入真正的搜索实现（如 Tavily）；测试时注入假实现。
    """
    if _search_fn is None:
        return ToolResult(
            name="web_search",
            status="unavailable",
            error="web_search_unavailable",
        )

    results = await _search_fn(query=query, max_results=max_results)
    evidence = [
        Evidence(
            source_id=r.get("source_id"),
            chunk_id="",  # 网页没有 chunk 概念，保持 Evidence 字段兼容
            title=r.get("title"),
            url=r.get("url"),
            text=r.get("text"),
        )
        for r in results
    ]
    return ToolResult(name="web_search", status="ok", evidence=evidence)


def build_web_search_tool(search_fn) -> Any:
    """构建 web_search 工具。"""
    from .tool_spec import ToolSpec

    async def _handler(query: str, max_results: int = DEFAULT_MAX_RESULTS):
        return await web_search(query=query, max_results=max_results, _search_fn=search_fn)

    return ToolSpec(
        name="web_search",
        description=(
            "联网搜索公开网页，获取某个主题/技术点的最新、权威信息。"
            "当知识库检索不到、或计划需要引用外部事实/资料时调用。"
        ),
        parameters=WEB_SEARCH_SCHEMA,
        handler=_handler,
        mode="llm",
        side_effects=False,
        feed_back=True,
    )


__all__ = ["WEB_SEARCH_SCHEMA", "DEFAULT_MAX_RESULTS", "web_search", "build_web_search_tool"]
