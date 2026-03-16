"""Database models for connectors."""

from __future__ import annotations


from sqlalchemy import Column, DateTime, String, Text, func
from sqlalchemy.ext.declarative import declarative_base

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
    metadata = Column(Text)  # JSON metadata
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
