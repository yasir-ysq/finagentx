"""Configuration for connectors."""

from __future__ import annotations

import os

from pydantic import Field
from pydantic_settings import BaseSettings


class ConnectorConfig(BaseSettings):
    """Configuration for connectors."""

    # Database settings (inherit from main app)
    database_url: str = Field(
        default="postgresql://postgres:password@localhost:5432/finagentx",
        description="Database connection URL",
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
    connector_oauth2_enabled: bool = Field(
        default=False,
        description="Enable OAuth2 authentication for connectors",
    )
    connector_oauth2_client_id: str = Field(
        default="finagentx-api",
        description="OAuth2 client ID for connectors",
    )
    connector_oauth2_client_secret: str = Field(
        default="",
        description="OAuth2 client secret for connectors",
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
        description="Google OAuth client ID (for OAuth mode)",
    )
    google_oauth_client_secret: str = Field(
        default="",
        description="Google OAuth client secret (for OAuth mode)",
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

    # Index settings
    index_endpoint: str = Field(
        default="http://localhost:8000",
        description="FinAgentX API endpoint for indexing",
    )

    class Config:
        env_prefix = "CONNECTOR_"
        case_sensitive = False
        extra = "ignore"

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
