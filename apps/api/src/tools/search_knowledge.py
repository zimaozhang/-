"""RAG 检索工具：查询改写 → 混合检索 → 重排 → Top-N 注入。

学习 Agent 用此工具查真实知识库（官方文档/课程大纲），为计划提供可溯源素材。
"""

from __future__ import annotations

from typing import Any

from .runtime import Evidence, ToolResult

# 检索参数（token/数量预算）
CANDIDATE_K = 20   # 初检宽召回
FINAL_K = 4        # 重排后精筛，注入 context
ALPHA = 0.7        # 混合检索 dense 权重

SEARCH_KNOWLEDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {"type": "string", "description": "检索查询（应是被改写后的精确查询）"},
        "topic": {"type": "string", "description": "主题/知识点，用于过滤，如 react、python", "default": ""},
        "top_k": {"type": "integer", "description": "期望返回的 chunk 数，默认 4", "default": FINAL_K},
    },
    "required": ["query"],
}


async def search_knowledge(
    query: str,
    topic: str = "",
    top_k: int = FINAL_K,
    *,
    _retriever=None,
) -> ToolResult:
    """执行一次检索，返回带溯源信息的证据列表。

    _retriever 注入真正的混合检索实现；测试时注入假检索器。
    """
    if _retriever is None:
        return ToolResult(
            name="search_knowledge",
            status="unavailable",
            error="retriever_unavailable",
        )

    chunks = await _retriever(query=query, topic=topic, top_k=top_k)
    evidence = [
        Evidence(
            source_id=c.get("source_id"),
            chunk_id=c.get("chunk_id"),
            text=c.get("text"),
            title=c.get("title"),
            url=c.get("url"),
        )
        for c in chunks
    ]
    return ToolResult(name="search_knowledge", status="ok", evidence=evidence)


def build_search_tool(retriever) -> Any:
    """构建 search_knowledge 工具。"""
    from .tool_spec import ToolSpec

    async def _handler(query: str, topic: str = "", top_k: int = FINAL_K):
        return await search_knowledge(
            query=query, topic=topic, top_k=top_k, _retriever=retriever
        )

    return ToolSpec(
        name="search_knowledge",
        description=(
            "检索学习知识库（官方文档/课程大纲），获取某个知识点的权威学习内容。"
            "当计划需要引用具体技术点、知识点顺序或学习资源时调用。"
        ),
        parameters=SEARCH_KNOWLEDGE_SCHEMA,
        handler=_handler,
        mode="llm",
        side_effects=False,
        feed_back=True,
    )


def build_context_from_results(results: list[ToolResult]) -> str:
    """把检索结果拼接成注入 prompt 的 context（带溯源标记）。"""
    lines: list[str] = []
    for r in results:
        for c in r.evidence:
            lines.append(
                f"[来源 {c.source_id}#{c.chunk_id} "
                f"({c.title or ''} | {c.url or ''})]\n{c.text or ''}"
            )
    return "\n\n---\n\n".join(lines)
