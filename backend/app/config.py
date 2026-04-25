"""Application configuration management."""

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Silicon Flow API Configuration
    silicon_flow_api_key: str = ""
    silicon_flow_base_url: str = "https://api.siliconflow.cn/v1"

    # Model Configuration
    chat_model: str = "Pro/zai-org/GLM-5.1"
    embedding_model: str = "BAAI/bge-large-zh-v1.5"

    # ChromaDB Configuration
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection_name: str = "knowledge_base"

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000

    # Huawei Web Search API Configuration
    huawei_web_search_enabled: bool = False
    huawei_credentials_path: str = ""
    huawei_web_search_url: str = "https://connect-api.cloud.huawei.com/api/aiNetworking/v1/webSearch"
    huawei_web_search_count: int = 5

    # Aliyun Web Search API Configuration
    aliyun_web_search_enabled: bool = False
    aliyun_web_search_api_key: str = ""
    aliyun_web_search_host: str = ""
    aliyun_web_search_workspace: str = "default"
    aliyun_web_search_service_id: str = "ops-web-search-001"
    aliyun_web_search_top_k: int = 5

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
