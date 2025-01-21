"""Application configuration."""
from typing import Optional
from pydantic_settings import BaseSettings
import os
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # Project Info
    PROJECT_NAME: str = "AI Flow Builder"
    PROJECT_VERSION: str = "1.0.0"
    PROJECT_DESCRIPTION: str = "A powerful workflow builder for AI components"
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 11520  # 8 days
    
    # Database
    MONGODB_URL: str
    DATABASE_NAME: str
    
    # Redis
    REDIS_URL: str
    
    # AI Model Providers
    OPENAI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    MISTRAL_API_KEY: Optional[str] = None
    
    # LLM Settings
    DEFAULT_MODEL: str = "gpt-3.5-turbo"
    
    class Config:
        env_file = ".env"

settings = Settings()
