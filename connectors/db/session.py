"""Database session management."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy.orm import Session, sessionmaker

from .database import get_engine


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Get a database session context manager.

    Usage:
        with get_db_session() as session:
            # Use session here
            session.query(...)
    """
    engine = get_engine()
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
