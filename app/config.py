from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:

    azure_endpoint: str = os.getenv("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
    azure_deployment: str = os.getenv("AZURE_OPENAI_DEPLOYMENT", "")
    azure_api_version: str = os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview")
    azure_api_key: str = os.getenv("AZURE_OPENAI_API_KEY", "")


    embedding_model: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    similarity_threshold: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.72"))


    llm_max_retries: int = int(os.getenv("LLM_MAX_RETRIES", "3"))

    @property
    def azure_configured(self) -> bool:
        return bool(self.azure_endpoint and self.azure_deployment and self.azure_api_key)

    @property
    def model_label(self) -> str:
        return self.azure_deployment or "azure-openai"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
