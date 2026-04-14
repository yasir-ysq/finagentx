"""Configuration for connectors."""

from __future__ import annotations

import os

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings
from shared import build_database_url, resolve_password_from_file


class ConnectorConfig(BaseSettings):
    """Configuration for connectors."""

    # Database settings
    database_url: str = Field(
        default="postgresql://postgres:password@postgres:5432/finagentx",
        description="Database connection URL (can be built from components)",
    )
    # Database components — try CONNECTOR_* first (Docker), fall back to unprefixed (local dev / main API vars)
    pg_host: str = Field(
        default="postgres",
        validation_alias=AliasChoices("CONNECTOR_PG_HOST", "PG_HOST"),
        description="PostgreSQL host",
    )
    pg_port: int = Field(
        default=5432,
        validation_alias=AliasChoices("CONNECTOR_PG_PORT", "PG_PORT"),
        description="PostgreSQL port",
    )
    app_db_user: str = Field(
        default="finagentx_app_user",
        validation_alias=AliasChoices("CONNECTOR_APP_DB_USER", "APP_DB_USER"),
        description="Database user",
    )
    app_db_password: str = Field(
        default="",
        validation_alias=AliasChoices("CONNECTOR_APP_DB_PASSWORD", "APP_DB_PASSWORD"),
        description="Database password (prefer using app_db_password_file)",
    )
    app_db_password_file: str | None = Field(
        default=None,
        validation_alias=AliasChoices("CONNECTOR_APP_DB_PASSWORD_FILE", "APP_DB_PASSWORD_FILE"),
        description="Path to file containing database password (Docker secrets)",
    )
    postgres_db: str = Field(
        default="finagentx",
        validation_alias=AliasChoices("CONNECTOR_POSTGRES_DB", "POSTGRES_DB"),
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
        # Resolve database password from file
        self.app_db_password = resolve_password_from_file(self.app_db_password, self.app_db_password_file)

        # Resolve OAuth2 client secret from file
        self.oauth2_client_secret = resolve_password_from_file(
            self.oauth2_client_secret, self.oauth2_client_secret_file
        )

        # Resolve Google OAuth client secret from file
        self.google_oauth_client_secret = resolve_password_from_file(
            self.google_oauth_client_secret, self.google_oauth_client_secret_file
        )

        # Build database_url from components if password is provided
        # This allows local dev to override with CONNECTOR_PG_HOST=localhost
        if self.app_db_password:
            database_url = build_database_url(
                user=self.app_db_user,
                password=self.app_db_password,
                host=self.pg_host,
                port=self.pg_port,
                database=self.postgres_db,
            )
            object.__setattr__(self, "database_url", database_url)

        return self

    @classmethod
    def from_env(cls) -> ConnectorConfig:
        """Load configuration from environment variables."""
        # Try to load from both main .env and connectors' .env file
        env_files = []

        # Check parent directory (main .env)
        parent_env = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
        if os.path.exists(parent_env):
            env_files.append(parent_env)

        # Check local .env files
        possible_env_paths = [
            ".env",
            ".env.example",
        ]

        for path in possible_env_paths:
            if os.path.exists(path):
                env_files.append(path)
                break

        # Load from all found env files (later files override earlier ones)
        if env_files:
            return cls(_env_file=env_files)
        return cls()


# Global config instance
config = ConnectorConfig.from_env()
