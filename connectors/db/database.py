"""Database setup and utilities."""

from __future__ import annotations

from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from .models import Base

# Global engine
_engine = None


def get_engine(database_url: str | None = None) -> Any:
    """Get or create the database engine."""
    global _engine

    if _engine is None:
        from ..config import ConnectorConfig

        config = ConnectorConfig.from_env()
        url = database_url or config.database_url

        _engine = create_engine(url)

        # Create the connectors schema if it doesn't exist
        with _engine.connect() as conn:
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS connectors"))
            conn.commit()

    return _engine


def init_database() -> None:
    """Initialize the database schema."""
    engine = get_engine()

    # Create all tables
    Base.metadata.create_all(engine)

    # Create the alembic version table in connectors schema
    with engine.connect() as conn:
        conn.execute(
            text("""
            CREATE TABLE IF NOT EXISTS connectors.alembic_version (
                version_num VARCHAR(32) NOT NULL,
                CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
            )
        """)
        )
        conn.commit()


def get_session() -> Any:
    """Get a database session."""
    engine = get_engine()
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()
