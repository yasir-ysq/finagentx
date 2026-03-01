# Configurations (paths, API keys, model settings)

from functools import cached_property
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Centralised application settings.

    Values are read from environment variables first, then from the .env file.
    Script-only variables (PG_SUPERUSER, APP_DB_USER, …) are intentionally
    omitted — those are consumed directly by the bootstrap scripts.
    """

    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    finagentx_env: str
    log_level: str = "INFO"
    pg_host: str = "localhost"
    pg_port: int = 5432
    app_db_user: str = "finagentx_app_user"
    app_db_password: str = "finagentx_app_pwd"
    database_url: str | None = None  # Override; if None, computed from components
    redis_url: str

    # --- Storage ---------------------------------------------------
    storage_backend: Literal["local", "s3", "gcs", "azure"] = "local"
    # Local
    storage_local_dir: str = str(Path.home() / ".finagentx" / "uploads")
    # AWS S3
    storage_s3_bucket: str = ""
    storage_s3_prefix: str = ""
    storage_s3_region: str | None = None
    # Google Cloud Storage
    storage_gcs_bucket: str = ""
    storage_gcs_prefix: str = ""
    # Azure Blob Storage
    storage_azure_connection_string: str = ""
    storage_azure_container: str = ""
    storage_azure_prefix: str = ""

    # --- FAISS Index -----------------------------------------------
    faiss_index_dir: str = str(Path.home() / ".finagentx" / "faiss_index")

    # --- Embeddings / LLM ------------------------------------------
    embedding_provider: Literal["openai", "huggingface"] = "huggingface"
    embedding_model: str = "all-MiniLM-L6-v2"
    llm_provider: Literal["openai", "huggingface", "ollama"] = "ollama"
    llm_model: str = "llama3"
    llm_temperature: float = 0.0
    ollama_base_url: str = "http://localhost:11434"

    @cached_property
    def effective_database_url(self) -> str:
        """Return DATABASE_URL if set in env/.env, otherwise create and return one using related vars  (PG_* and APP_DB_* vars)."""
        if self.database_url:
            return self.database_url
        return f"postgresql://{self.app_db_user}:{self.app_db_password}@{self.pg_host}:{self.pg_port}/finagentx_{self.finagentx_env}"


settings = Settings()
