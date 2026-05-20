# Configurations (paths, API keys, model settings)

import os
from functools import cached_property
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from shared import build_database_url, resolve_password_from_file

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Secret-file helper (Docker secrets / cloud secret-manager convention)
# ---------------------------------------------------------------------------


def read_secret(env_var: str, default: str = "") -> str:
    """Read a secret value, checking ``{env_var}_FILE`` first.

    Resolution order:
      1. If the env var ``{env_var}_FILE`` is set **and** the path exists,
         read the file contents (stripped).
      2. Otherwise fall back to the env var ``{env_var}`` itself.
      3. If neither is set, return *default*.

    This follows the convention used by the official Docker images (e.g.
    ``POSTGRES_PASSWORD_FILE``) and works identically in Docker Compose
    and cloud-managed secret mounts.
    """
    file_path = os.getenv(f"{env_var}_FILE")
    if file_path:
        p = Path(file_path)
        if p.is_file():
            return p.read_text().strip()
    return os.getenv(env_var, default)


class Settings(BaseSettings):
    """Centralised application settings.

    Resolution order (highest to lowest precedence):
      1. Actual environment variables (e.g. ``export LOG_LEVEL=DEBUG``)
      2. The ``.env`` file in the project root
      3. Field defaults in this file (config.py) — e.g. ``log_level: str = "INFO"``

    In other words: an env var always overrides ``.env``, and ``.env`` always
    overrides a hard-coded default in config.py.

    Secrets support the ``*_FILE`` convention: set e.g.
    ``APP_DB_PASSWORD_FILE=/run/secrets/pg_password`` and the value will be
    read from that file automatically (Docker secrets / cloud secret mounts).
    """

    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    finagentx_env: str
    log_level: str = "INFO"
    pg_host: str = "postgres"
    pg_port: int = 5432
    app_db_user: str = "finagentx_app_user"
    app_db_password: str = ""
    database_url: str | None = None  # Override; if None, computed from components
    redis_url: str

    # Secret-file paths (set by Docker Compose secrets or cloud mounts)
    app_db_password_file: str | None = None

    # --- Storage ---------------------------------------------------
    storage_backend: Literal["local", "s3", "gcs", "azure"] = "local"
    # Local
    storage_local_dir: str = "/app/data/uploads"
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
    faiss_index_dir: str = "/app/data/faiss_index"

    # --- Keycloak / OAuth2 ------------------------------------------
    keycloak_url: str = "http://keycloak:8080"
    keycloak_realm: str = "finagentx"
    oauth2_enabled: bool = True

    # --- Embeddings / LLM ------------------------------------------
    embedding_provider: Literal["openai", "huggingface"] = "huggingface"
    embedding_model: str = "all-MiniLM-L6-v2"
    llm_provider: Literal["openai", "huggingface", "ollama"] = "ollama"
    llm_model: str = "llama3"
    llm_temperature: float = 0.0
    ollama_base_url: str = "http://ollama:11434"

    # --- RAG Prompt ------------------------------------------------
    rag_prompt_type: Literal["strict", "hybrid", "llm_only"] = "strict"

    # -----------------------------------------------------------------
    # Resolve *_FILE secrets after all fields are populated
    # -----------------------------------------------------------------
    @model_validator(mode="after")
    def _resolve_file_secrets(self) -> "Settings":
        """Read secrets from ``*_FILE`` paths when set (Docker secrets)."""
        self.app_db_password = resolve_password_from_file(
            self.app_db_password, self.app_db_password_file
        )
        return self

    @cached_property
    def effective_database_url(self) -> str:
        """Return DATABASE_URL if set, else build from PG_*/APP_DB_* vars."""
        if self.database_url:
            return self.database_url
        return build_database_url(
            user=self.app_db_user,
            password=self.app_db_password,
            host=self.pg_host,
            port=self.pg_port,
            database=f"finagentx_{self.finagentx_env}",
        )


settings = Settings()
