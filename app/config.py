from functools import lru_cache
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application configuration managed through Pydantic Settings.
    Loads environment variables from `.env` file or environment overrides.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # General Application Settings
    APP_ENV: Literal["development", "staging", "production"] = "development"
    APP_NAME: str = "Secure Agentic AI Project Manager"
    LOG_LEVEL: str = "INFO"

    # API & Host Settings
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    FRONTEND_PORT: int = 8501

    # Groq LLM Configuration
    # Uses Llama 3.3 70B Versatile on Groq (high quality, fast token/sec on free tier)
    GROQ_API_KEY: str = Field(default="test_groq_api_key", description="Groq Cloud API Key")
    GROQ_MODEL: str = Field(default="llama-3.3-70b-versatile", description="Model name hosted on Groq")
    GROQ_TEMPERATURE: float = Field(default=0.1, ge=0.0, le=1.0)
    GROQ_MAX_TOKENS: int = Field(default=4096, ge=1)

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./project_assistant.db"

    # Security & Guardrails
    SECRET_KEY: str = "dev_secret_key_needs_replacement_in_production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REQUIRE_CONFIRMATION_FOR_WRITES: bool = True
    ENABLE_PII_REDACTION: bool = True

    # MCP / External Service Integrations
    NOTION_API_KEY: str = ""
    JIRA_INSTANCE_URL: str = ""
    JIRA_USER_EMAIL: str = ""
    JIRA_API_TOKEN: str = ""
    GMAIL_CREDENTIALS_FILE: str = "credentials.json"
    GMAIL_TOKEN_FILE: str = "token.json"


@lru_cache()
def get_settings() -> Settings:
    """Returns cached singleton configuration instance."""
    return Settings()
