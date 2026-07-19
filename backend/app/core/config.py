from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    llm_api_key: SecretStr
    llm_base_url: str
    llm_model: str

    database_url: str = (
        "postgresql+asyncpg://postgres:postgres"
        "@localhost:5432/agent_interviewer"
    )

    checkpoint_database_url: str = (
        "postgresql://postgres:postgres"
        "@localhost:5432/agent_interviewer"
        "?sslmode=disable"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
