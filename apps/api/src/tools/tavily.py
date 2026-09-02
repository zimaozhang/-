"""Tavily 联网搜索的 HTTP 客户端（provider 层）。

与 ``ai/compatible.py`` 对称：这里是"搜索 provider"而非"模型 provider"。
只负责把 Tavily 的 REST 响应归一化成 ``[{source_id, title, url, text}]``，
供 ``tools/web_search.py`` 使用。``_normalize_response`` 是纯函数，测试可离线覆盖。
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import httpx

DEFAULT_BASE_URL = "https://api.tavily.com/search"
DEFAULT_MAX_RESULTS = 5


class TavilyWebSearch:
    """Tavily Search API 的最小封装（Bearer 鉴权，POST /search）。"""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        max_results: int = DEFAULT_MAX_RESULTS,
        timeout: float = 20.0,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._max_results = max_results
        self._timeout = timeout

    async def search(self, query: str, max_results: int | None = None) -> list[dict[str, Any]]:
        """执行搜索并返回归一化结果。网络错误/非 2xx 返回空列表（优雅降级）。"""
        payload = {
            "query": query,
            "max_results": max_results if max_results is not None else self._max_results,
            "search_depth": "basic",
        }
        headers = {"Authorization": f"Bearer {self._api_key}"}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(self._base_url, json=payload, headers=headers)
            response.raise_for_status()
        except httpx.HTTPError:
            # 搜索失败不应让整个规划崩溃：返回空证据，planner 无证据也能继续。
            return []
        return self._normalize_response(response.json())

    @staticmethod
    def _normalize_response(data: dict[str, Any]) -> list[dict[str, Any]]:
        """把 Tavily 响应归一化成工具层期望的 ``{source_id, title, url, text}``。"""
        normalized: list[dict[str, Any]] = []
        for item in data.get("results") or []:
            url = item.get("url") or ""
            text = item.get("content") or item.get("raw_content") or ""
            normalized.append({
                "source_id": urlparse(url).netloc or url,
                "title": item.get("title") or "",
                "url": url,
                "text": text,
            })
        return normalized


def build_web_search_fn(settings) -> Any:
    """根据配置构建联网搜索函数；未启用或无 key 时返回 ``None``（优雅降级）。"""
    if getattr(settings, "web_search_provider", "none").lower() != "tavily":
        return None
    api_key = getattr(settings, "web_search_api_key", "")
    if not api_key:
        return None
    max_results = getattr(settings, "web_search_max_results", DEFAULT_MAX_RESULTS)
    return TavilyWebSearch(api_key, max_results=max_results).search


__all__ = ["TavilyWebSearch", "build_web_search_fn", "DEFAULT_BASE_URL", "DEFAULT_MAX_RESULTS"]
