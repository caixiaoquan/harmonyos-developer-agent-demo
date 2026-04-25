"""Huawei Web Search API service.

Reference: https://developer.huawei.com/consumer/cn/doc/AppGallery-connect-References/agc-ainetworking-websearch-0000002315935689
"""

import json
import httpx
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

import jwt

from app.config import get_settings


@dataclass
class WebPage:
    """Web page search result."""
    url: str
    title: str
    content: str
    chunk: str
    site_name: Optional[str] = None
    site_icon: Optional[str] = None
    rank: int = 0
    publish_time: Optional[str] = None


class HuaweiWebSearchService:
    """Huawei AI Networking Web Search service."""

    def __init__(self):
        settings = get_settings()
        self.enabled = settings.huawei_web_search_enabled
        self.api_url = settings.huawei_web_search_url
        self.default_count = settings.huawei_web_search_count
        self.credentials_path = settings.huawei_credentials_path

        self._credentials: Optional[Dict] = None
        self._token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None

    def _load_credentials(self) -> Dict:
        """Load credentials from JSON file."""
        if self._credentials is not None:
            return self._credentials

        if not self.credentials_path:
            raise ValueError("Huawei credentials path not configured")

        cred_path = Path(self.credentials_path)
        if not cred_path.exists():
            raise FileNotFoundError(f"Credentials file not found: {cred_path}")

        with open(cred_path, "r", encoding="utf-8") as f:
            self._credentials = json.load(f)

        return self._credentials

    def _generate_jwt_token(self) -> str:
        """Generate JWT token for authentication."""
        credentials = self._load_credentials()

        private_key = credentials.get("private_key", "")
        if not private_key:
            raise ValueError("private_key not found in credentials")

        payload = {
            "aud": "https://oauth-login.cloud.huawei.com/oauth2/v3/token",
            "iss": credentials.get("sub_account", ""),
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(minutes=60),
        }

        headers = {
            "alg": "PS256",
            "typ": "JWT",
            "kid": credentials.get("key_id", ""),
        }

        token = jwt.encode(
            payload=payload,
            key=private_key,
            headers=headers,
            algorithm="PS256",
        )

        return token

    def _get_token(self) -> str:
        """Get valid JWT token, refresh if expired."""
        now = datetime.utcnow()

        if self._token and self._token_expires_at and now < self._token_expires_at:
            return self._token

        self._token = self._generate_jwt_token()
        self._token_expires_at = now + timedelta(minutes=55)
        return self._token

    async def search(
        self,
        query: str,
        count: Optional[int] = None,
        freshness: Optional[str] = None,
        sites: Optional[List[str]] = None,
        category: Optional[str] = None,
    ) -> List[WebPage]:
        """Execute web search.

        Args:
            query: Search query string
            count: Number of results (1-50), default from config
            freshness: Time filter - oneDay, oneWeek, oneMonth, oneYear, noLimit
            sites: List of specific sites to search
            category: Category filter - finance, medical, technology, news

        Returns:
            List of WebPage results
        """
        if not self.enabled:
            raise RuntimeError("Huawei web search is not enabled")

        token = self._get_token()

        request_body: Dict[str, Any] = {
            "query": query,
            "count": count or self.default_count,
        }

        if freshness:
            request_body["freshness"] = freshness
        if sites:
            request_body["sites"] = json.dumps(sites)
        if category:
            request_body["category"] = category

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.api_url,
                json=request_body,
                headers=headers,
            )

        if response.status_code != 200:
            raise RuntimeError(f"Web search API error: {response.status_code} - {response.text}")

        data = response.json()

        if data.get("code", 0) != 0:
            raise RuntimeError(f"Web search API error: {data.get('msg', 'Unknown error')}")

        results = []
        for item in data.get("webResult", []):
            results.append(WebPage(
                url=item.get("url", ""),
                title=item.get("title", ""),
                content=item.get("content", ""),
                chunk=item.get("chunk", ""),
                site_name=item.get("siteName"),
                site_icon=item.get("siteIcon"),
                rank=item.get("rank", 0),
                publish_time=item.get("publishTime"),
            ))

        return results

    def format_results(self, results: List[WebPage], query: str) -> str:
        """Format search results for LLM consumption."""
        if not results:
            return f"未找到与 '{query}' 相关的搜索结果。"

        lines = [f"搜索关键词: {query}\n"]
        lines.append(f"找到 {len(results)} 条相关结果:\n")

        for i, page in enumerate(results, 1):
            lines.append(f"### [{page.title}]({page.url})")
            if page.site_name:
                lines.append(f"来源: {page.site_name}")
            lines.append(f"\n{page.chunk}\n")
            lines.append("---\n")

        return "\n".join(lines)


_huawei_search_service: Optional[HuaweiWebSearchService] = None


def get_huawei_search_service() -> HuaweiWebSearchService:
    """Get or create the global Huawei search service instance."""
    global _huawei_search_service
    if _huawei_search_service is None:
        _huawei_search_service = HuaweiWebSearchService()
    return _huawei_search_service
