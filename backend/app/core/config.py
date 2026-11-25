from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, read from the environment or a local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    database_url: str = "postgresql+psycopg://talentdesk:talentdesk@db:5432/talentdesk"
    tools_database_url: str = (
        "postgresql+psycopg://talentdesk_ro:ro_password@db:5432/talentdesk"
    )
    redis_url: str = "redis://redis:6379/0"

    jwt_secret: str = "dev-only-change-me-please-use-32-chars"
    jwt_expire_minutes: int = Field(default=60, gt=0)

    llm_provider: Literal["groq", "gemini"] = "groq"
    groq_api_key: str = ""
    gemini_api_key: str = ""
    llm_model: str = "llama-3.3-70b-versatile"
    llm_timeout_seconds: float = Field(default=30.0, gt=0)

    embed_model: str = "BAAI/bge-small-en-v1.5"
    embed_cache_dir: Path = Path("/opt/fastembed-cache")
    similarity_threshold: float = Field(default=0.25, ge=0.0, le=1.0)

    upload_dir: Path = Path("/app/uploads")
    max_upload_mb: int = Field(default=10, gt=0)

    seed_on_start: bool = True
    cors_origins: str = "http://localhost:5173"

    @field_validator("jwt_secret")
    @classmethod
    def validate_secret_length(cls, value: str) -> str:
        if len(value) < 16:
            raise ValueError("JWT_SECRET must be at least 16 characters")
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
