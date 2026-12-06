"""Application settings, read from environment variables or a .env file."""
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Project
    PROJECT_NAME: str = "AI Flow Builder"
    PROJECT_VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    LOG_LEVEL: str = "INFO"

    # Security
    SECRET_KEY: str = Field(min_length=16)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    CORS_ORIGINS: List[str] = ["http://localhost:8000"]

    # Storage
    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "aiflowbuilder"
    REDIS_URL: Optional[str] = None  # caching is skipped when unset
    LLM_CACHE_TTL_SECONDS: int = 3600

    # LLM providers (only the ones you configure can be used)
    OPENAI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    MISTRAL_API_KEY: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    # Workflow limits
    MAX_NODES_PER_WORKFLOW: int = 50
    MAX_EDGES_PER_WORKFLOW: int = 100
    NODE_TIMEOUT_SECONDS: float = 60.0


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
