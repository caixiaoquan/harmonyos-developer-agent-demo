"""Aliyun OpenSearch Web Search Service.

Reference: https://help.aliyun.com/zh/open-search/search-platform/developer-reference/web-search
"""

import httpx
import logging
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class AliyunSearchResult:
    """Single search result from Aliyun web search."""
    title: str
    link: str
    snippet: str
    content: str
    position: int


class AliyunWebSearchService:
    """Aliyun OpenSearch Web Search Service."""

    def __init__(
        self,
        api_key: str,
        host: str,
        workspace: str = "default",
        service_id: str = "ops-web-search-001",
        timeout: float = 30.0,
    ):
        self.api_key = api_key
        self.host = host.rstrip("/")
        self.workspace = workspace
        self.service_id = service_id
        self.timeout = timeout

        self.base_url = f"{self.host}/v3/openapi/workspaces/{self.workspace}/web-search/{self.service_id}"

    async def search(
        self,
        query: str,
        top_k: int = 5,
        query_rewrite: bool = True,
        content_type: str = "snippet",
        history: Optional[List[Dict[str, str]]] = None,
    ) -> List[AliyunSearchResult]:
        """Execute web search using Aliyun OpenSearch API.

        Args:
            query: Search query string
            top_k: Number of results to return (default: 5)
            query_rewrite: Whether to rewrite query using LLM (default: True)
            content_type: "snippet" or "summary" (default: "snippet")
            history: Conversation history for context

        Returns:
            List of AliyunSearchResult objects
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        payload = {
            "query": query,
            "query_rewrite": query_rewrite,
            "top_k": top_k,
            "content_type": content_type,
        }

        if history:
            payload["history"] = history

        logger.info("[Aliyun Web Search] Request: %s", payload)

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.base_url,
                headers=headers,
                json=payload,
            )

        if response.status_code != 200:
            error_msg = f"Aliyun API error: {response.status_code} - {response.text}"
            logger.error("[Aliyun Web Search] %s", error_msg)
            raise RuntimeError(error_msg)

        data = response.json()
        logger.info("[Aliyun Web Search] Response: %s", data)

        results = []
        search_results = data.get("result", {}).get("search_result", [])

        for item in search_results:
            results.append(AliyunSearchResult(
                title=item.get("title", ""),
                link=item.get("link", ""),
                snippet=item.get("snippet", ""),
                content=item.get("content", ""),
                position=item.get("position", 0),
            ))

        return results

    def format_results(
        self,
        results: List[AliyunSearchResult],
        query: str,
    ) -> str:
        """Format search results for display.

        Args:
            results: List of search results
            query: Original search query

        Returns:
            Formatted string of search results
        """
        if not results:
            return f"未找到与 '{query}' 相关的搜索结果。"

        output_parts = [f"联网搜索 '{query}' 找到以下信息:\n"]

        for i, result in enumerate(results, 1):
            output_parts.append(f"[结果{i}] {result.title}")
            output_parts.append(f"链接: {result.link}")
            output_parts.append(f"摘要: {result.snippet}")
            output_parts.append("")

        return "\n".join(output_parts)


_aliyun_search_service: Optional[AliyunWebSearchService] = None


def get_aliyun_search_service() -> Optional[AliyunWebSearchService]:
    """Get or create the Aliyun search service instance."""
    global _aliyun_search_service

    if _aliyun_search_service is not None:
        return _aliyun_search_service

    from app.config import get_settings
    settings = get_settings()

    if not settings.aliyun_web_search_enabled:
        logger.info("[Aliyun Web Search] Service disabled")
        return None

    if not settings.aliyun_web_search_api_key:
        logger.warning("[Aliyun Web Search] API key not configured")
        return None

    if not settings.aliyun_web_search_host:
        logger.warning("[Aliyun Web Search] Host not configured")
        return None

    _aliyun_search_service = AliyunWebSearchService(
        api_key=settings.aliyun_web_search_api_key,
        host=settings.aliyun_web_search_host,
        workspace=settings.aliyun_web_search_workspace,
        service_id=settings.aliyun_web_search_service_id,
    )

    return _aliyun_search_service
