"""Embedding service using Silicon Flow API."""

from openai import AsyncOpenAI
from typing import List
from app.config import get_settings


class EmbeddingService:
    """Service for generating text embeddings."""

    def __init__(self):
        settings = get_settings()
        self.client = AsyncOpenAI(
            api_key=settings.silicon_flow_api_key,
            base_url=settings.silicon_flow_base_url,
        )
        self.model = settings.embedding_model

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts."""
        if not texts:
            return []

        response = await self.client.embeddings.create(
            model=self.model,
            input=texts,
        )

        return [item.embedding for item in response.data]

    async def embed_query(self, query: str) -> List[float]:
        """Generate embedding for a single query."""
        embeddings = await self.embed_texts([query])
        return embeddings[0] if embeddings else []
