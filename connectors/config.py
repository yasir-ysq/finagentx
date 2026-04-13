"""Configuration for connectors."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings


class ConnectorConfig(BaseSettings):
    """Configuration for connectors."""

    # Database settings
    database_url: str = Field(
        default="postgresql://postgres:password@postgres:5432/finagentx",
        description="Database connection URL (can be built from components)",
    )
    # Database components (for building URL from secrets)
    pg_host: str = Field(
        default="postgres",
        description="PostgreSQL host",
    )
    pg_port: int = Field(
        default=5432,
        description="PostgreSQL port",
    )
    app_db_user: str = Field(
        default="finagentx_app_user",
        description="Database user",
    )
    app_db_password: str = Field(
        default="",
        description="Database password (prefer using app_db_password_file)",
    )
    app_db_password_file: str | None = Field(
        default=None,
        description="Path to file containing database password (Docker secrets)",
    )
    postgres_db: str = Field(
        default="finagentx",
        description="Database name",
    )

    # OAuth2 settings (inherit from main app)
    keycloak_url: str = Field(
        default="http://localhost:8080",
        description="Keycloak server URL",
    )
    keycloak_realm: str = Field(
        default="finagentx",
        description="Keycloak realm name",
    )

    # Connector-specific OAuth2
    oauth2_enabled: bool = Field(
        default=False,
        description="Enable OAuth2 authentication for connectors",
    )
    oauth2_client_id: str = Field(
        default="finagentx-api-client",
        description="OAuth2 client ID for connectors",
    )
    oauth2_client_secret: str = Field(
        default="",
        description="OAuth2 client secret (prefer using oauth2_client_secret_file)",
    )
    oauth2_client_secret_file: str | None = Field(
        default=None,
        description="Path to file containing OAuth2 client secret (Docker secrets)",
    )

    # Google API settings
    google_auth_mode: str = Field(
        default="service_account",
        description="Google auth mode: 'service_account' or 'oauth'",
    )
    google_credentials_path: str = Field(
        default="",
        description="Path to Google service account credentials JSON file",
    )
    google_oauth_client_id: str = Field(
        default="",
        description="Google OAuth client ID (not a secret, can be in .env)",
    )
    google_oauth_client_secret: str = Field(
        default="",
        description="Google OAuth client secret (prefer using google_oauth_client_secret_file)",
    )
    google_oauth_client_secret_file: str | None = Field(
        default=None,
        description="Path to file containing Google OAuth client secret (Docker secrets)",
    )
    google_oauth_client_config_path: str = Field(
        default="",
        description="Path to Google OAuth client credentials JSON file (alternative to client_id/secret)",
    )
    google_oauth_tokens_path: str = Field(
        default="",
        description="Path to stored OAuth tokens JSON file (for OAuth mode)",
    )
    google_drive_folder_id: str = Field(
        default="",
        description="Google Drive folder ID to sync from",
    )
    google_calendar_id: str = Field(
        default="primary",
        description="Google Calendar ID to sync from",
    )
    oauth_callback_url: str = Field(
        default="http://localhost:8080",
        description="OAuth callback URL for browser authentication",
    )

    # Index settings
    index_endpoint: str = Field(
        default="http://localhost:8000",
        description="FinAgentX API endpoint for indexing",
    )

    class Config:
        env_prefix = "CONNECTOR_"
        case_sensitive = False
        extra = "ignore"

    @model_validator(mode="after")
    def _resolve_file_secrets(self) -> "ConnectorConfig":
        """Read secrets from *_FILE paths when set (Docker secrets pattern)."""
        # Map value fields to their corresponding *_FILE fields
        _file_fields = {
            "app_db_password": "app_db_password_file",
            "oauth2_client_secret": "oauth2_client_secret_file",
            "google_oauth_client_secret": "google_oauth_client_secret_file",
        }
        for value_field, file_field in _file_fields.items():
            file_path = getattr(self, file_field, None)
            if file_path and Path(file_path).is_file():
                secret = Path(file_path).read_text().strip()
                object.__setattr__(self, value_field, secret)

        # Build database_url from components if password was loaded from file
        if self.app_db_password and not self.database_url.startswith("postgresql://"):
            database_url = (
                f"postgresql://{self.app_db_user}:{self.app_db_password}"
                f"@{self.pg_host}:{self.pg_port}/{self.postgres_db}"
            )
            object.__setattr__(self, "database_url", database_url)

        return self

    @classmethod
    def from_env(cls) -> ConnectorConfig:
        """Load configuration from environment variables."""
        # Try to load from connectors' own .env file first
        env_file = None
        possible_env_paths = [
            ".env",
            ".env.example",
        ]

        for path in possible_env_paths:
            if os.path.exists(path):
                env_file = path
                break

        return cls(_env_file=env_file if env_file else None)


# Global config instance
config = ConnectorConfig.from_env()
