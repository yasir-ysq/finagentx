# Configurations (paths, API keys, model settings)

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

    finagentx_env: str = "developer"
    log_level: str = "INFO"
    database_url: str = ""
    redis_url: str = "redis://localhost:6379/0"


settings = Settings()
