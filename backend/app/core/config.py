from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://talentdesk:talentdesk@localhost:5432/talentdesk"
    tools_database_url: str = "postgresql+psycopg://talentdesk_ro:ro_password@localhost:5432/talentdesk"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "development-only-change-me"
    jwt_expire_minutes: int = 60
    llm_provider: str = "groq"
    groq_api_key: str = ""
    gemini_api_key: str = ""
    llm_model: str = "openai/gpt-oss-120b"
    embed_model: str = "BAAI/bge-small-en-v1.5"
    similarity_threshold: float = 0.35
    upload_dir: str = "/data/uploads"
    max_upload_mb: int = 20
    seed_on_start: bool = False
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    tools_db_password: str = "readonly"
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

