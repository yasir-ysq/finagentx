"""Database models for connectors."""

from __future__ import annotations

from sqlalchemy import Boolean, Column, DateTime, String, Text, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class ConnectorState(Base):
    """Stores connector state and sync tokens."""

    __tablename__ = "connector_state"
    __table_args__ = {"schema": "connectors"}

    connector_name = Column(String(100), primary_key=True)
    key = Column(String(100), primary_key=True)
    value = Column(Text)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class SyncManifest(Base):
    """Stores content hashes for deduplication."""

    __tablename__ = "sync_manifest"
    __table_args__ = {"schema": "connectors"}

    content_id = Column(String(500), primary_key=True)
    content_hash = Column(String(64), nullable=False)  # SHA-256 hash
    metadata_json = Column(Text)  # JSON metadata
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class OAuthToken(Base):
    """Stores OAuth tokens for various providers per user.

    Each user (identified by email) can have separate OAuth tokens for different
    providers (google_drive, google_calendar, etc.).
    """

    __tablename__ = "oauth_tokens"
    __table_args__ = {"schema": "connectors"}

    provider = Column(String(50), primary_key=True)  # e.g., "google_drive", "google_calendar"
    user_email = Column(String(255), primary_key=True)  # User's email address
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text)  # May be null for some providers
    client_id = Column(String(255), nullable=False)
    client_secret = Column(String(255), nullable=False)
    scopes = Column(Text)  # Comma-separated scopes
    expires_at = Column(DateTime)  # Token expiration time
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
