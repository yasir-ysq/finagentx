"""Base classes for connectors."""

from __future__ import annotations

import hashlib
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from config import ConnectorConfig

logger = logging.getLogger(__name__)


class ConnectorState:
    """Manages connector state and sync tokens."""

    def __init__(self, db_session: Session, connector_name: str):
        self.db = db_session
        self.connector_name = connector_name

    def get_state(self, key: str) -> str | None:
        """Get a state value."""
        try:
            result = self.db.execute(
                text("""
                    SELECT value FROM connectors.connector_state
                    WHERE connector_name = :connector_name AND key = :key
                """),
                {"connector_name": self.connector_name, "key": key},
            )
            row = result.fetchone()
            return row[0] if row else None
        except Exception:
            self.db.rollback()
            raise

    def set_state(self, key: str, value: str) -> None:
        """Set a state value."""
        try:
            self.db.execute(
                text("""
                    INSERT INTO connectors.connector_state (connector_name, key, value, updated_at)
                    VALUES (:connector_name, :key, :value, :updated_at)
                    ON CONFLICT (connector_name, key)
                    DO UPDATE SET value = :value, updated_at = :updated_at
                """),
                {
                    "connector_name": self.connector_name,
                    "key": key,
                    "value": value,
                    "updated_at": datetime.utcnow(),
                },
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise


class SyncManifest:
    """Manages content deduplication using SHA-256 hashes."""

    def __init__(self, db_session: Session):
        self.db = db_session

    def get_content_hash(self, content_id: str) -> str | None:
        """Get the stored hash for a content ID."""
        try:
            result = self.db.execute(
                text("""
                    SELECT content_hash FROM connectors.sync_manifest
                    WHERE content_id = :content_id
                """),
                {"content_id": content_id},
            )
            row = result.fetchone()
            return row[0] if row else None
        except Exception:
            self.db.rollback()
            raise

    def set_content_hash(self, content_id: str, content_hash: str, metadata: dict[str, Any] | None = None) -> None:
        """Set the hash for a content ID."""
        try:
            self.db.execute(
                text("""
                    INSERT INTO connectors.sync_manifest (content_id, content_hash, metadata_json, updated_at)
                    VALUES (:content_id, :content_hash, :metadata_json, :updated_at)
                    ON CONFLICT (content_id)
                    DO UPDATE SET content_hash = :content_hash, metadata_json = :metadata_json, updated_at = :updated_at
                """),
                {
                    "content_id": content_id,
                    "content_hash": content_hash,
                    "metadata_json": json.dumps(metadata) if metadata else None,
                    "updated_at": datetime.utcnow(),
                },
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def is_content_changed(self, content_id: str, content: bytes | str) -> bool:
        """Check if content has changed since last sync.

        NOTE: This is now read-only. Call ``update_content_hash`` explicitly
        after the content has been successfully indexed so the manifest is
        only updated on success.
        """
        if isinstance(content, str):
            content_bytes = content.encode("utf-8")
        else:
            content_bytes = content

        current_hash = hashlib.sha256(content_bytes).hexdigest()
        stored_hash = self.get_content_hash(content_id)

        return stored_hash != current_hash

    def update_content_hash(
        self, content_id: str, content: bytes | str, metadata: dict[str, Any] | None = None
    ) -> None:
        """Persist the content hash after successful indexing."""
        if isinstance(content, str):
            content_bytes = content.encode("utf-8")
        else:
            content_bytes = content

        current_hash = hashlib.sha256(content_bytes).hexdigest()
        self.set_content_hash(content_id, current_hash, metadata)


class BaseConnector(ABC):
    """Base class for all connectors."""

    def __init__(self, config: ConnectorConfig | None = None):
        self.config = config or ConnectorConfig.from_env()
        self.engine = create_engine(self.config.database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.state = ConnectorState(self.SessionLocal(), self.__class__.__name__)
        self.manifest = SyncManifest(self.SessionLocal())

        # Setup HTTP client with OAuth2 if enabled
        self.http_client = httpx.Client()
        if self.config.oauth2_enabled:
            self._setup_oauth2()

    def _setup_oauth2(self) -> None:
        """Setup OAuth2 authentication."""
        token_url = f"{self.config.keycloak_url}/realms/{self.config.keycloak_realm}/protocol/openid-connect/token"

        response = httpx.post(
            token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.config.oauth2_client_id,
                "client_secret": self.config.oauth2_client_secret,
            },
        )

        if response.status_code == 200:
            token_data = response.json()
            access_token = token_data["access_token"]
            self.http_client.headers["Authorization"] = f"Bearer {access_token}"
        else:
            raise RuntimeError(f"Failed to get OAuth2 token: {response.text}")

    @abstractmethod
    def sync(self) -> None:
        """Sync data from the external service."""
        pass

    def index_content(self, content: str | bytes, metadata: dict[str, Any]) -> None:
        """Index content to FinAgentX.

        Text content (str) is sent to POST /api/v1/documents/ingest as JSON — no
        file is written to disk and updates are upserted by source_id.

        Binary content (bytes) is sent to POST /api/v1/documents/ as a multipart
        file upload (used for Drive files that have a real filename and extension).

        Raises
        ------
        RuntimeError
            If the index endpoint is not configured or the API returns a
            non-success status code.
        httpx.HTTPError
            If the HTTP request itself fails (connection refused, timeout, etc.).
        """
        if not self.config.index_endpoint:
            raise RuntimeError("No index endpoint configured (CONNECTOR_INDEX_ENDPOINT)")

        if isinstance(content, str):
            self._index_text_content(content, metadata)
        else:
            self._index_file_content(content, metadata)

    def _index_text_content(self, content: str, metadata: dict[str, Any]) -> None:
        """Send plain-text content to the structured ingest endpoint (no file I/O)."""
        source = metadata.get("source", "connector")
        item_id = metadata.get("event_id") or metadata.get("file_id") or metadata.get("title", "unknown")
        source_id = f"{source}:{item_id}"

        payload = {
            "content": content,
            "source_id": source_id,
            "title": metadata.get("title", source_id),
            "metadata": metadata,
        }

        response = self.http_client.post(
            f"{self.config.index_endpoint}/api/v1/documents/ingest",
            json=payload,
        )

        if response.status_code in (200, 202):
            logger.info("Successfully indexed content: %s", metadata.get("title", "unknown"))
        else:
            raise RuntimeError(
                f"Failed to index content '{metadata.get('title', 'unknown')}': "
                f"HTTP {response.status_code} – {response.text}"
            )

    def _index_file_content(self, content: bytes, metadata: dict[str, Any]) -> None:
        """Upload binary content as a multipart file (used for Drive files)."""
        filename = metadata.get("title", "content")
        files = {"file": (filename, content, "application/octet-stream")}
        data = {"metadata": json.dumps(metadata)}

        response = self.http_client.post(
            f"{self.config.index_endpoint}/api/v1/documents/",
            files=files,
            data=data,
        )

        if response.status_code in (200, 202):
            logger.info("Successfully indexed content: %s", metadata.get("title", "unknown"))
        else:
            raise RuntimeError(
                f"Failed to index content '{metadata.get('title', 'unknown')}': "
                f"HTTP {response.status_code} – {response.text}"
            )

    def close(self) -> None:
        """Clean up resources."""
        self.http_client.close()
        self.SessionLocal.close_all()
        self.engine.dispose()
