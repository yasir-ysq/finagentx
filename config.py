# Configurations (paths, API keys, model settings)

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralised application settings.

    Values are read from environment variables first, then from the .env file.
    Script-only variables (PG_SUPERUSER, APP_DB_USER, …) are intentionally
    omitted — those are consumed directly by the bootstrap scripts.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    finagentx_env: str
    log_level: str
    database_url: str
    redis_url: str

    # --- Embedding configuration --------------------------------
    # "openai" (paid, requires OPENAI_API_KEY) or "huggingface" (free, runs locally)
    embedding_provider: Literal["openai", "huggingface"] = "openai"
    # Model name passed to the chosen provider.
    # OpenAI default: "text-embedding-3-small"
    # HuggingFace default: "all-MiniLM-L6-v2"
    embedding_model: str = ""


settings = Settings()
