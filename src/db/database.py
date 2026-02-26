"""Database connection and session management."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from config import settings
from src.logging_config import get_logger

logger = get_logger(__name__)

if not settings.database_url:
    raise RuntimeError(
        "DATABASE_URL is not set. Create a .env file (or export DATABASE_URL) "
        "and restart the API/worker."
    )

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency for getting database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_migrations():
    """Run Alembic migrations programmatically (upgrade to head).

    This is intended for use in application startup scripts or entrypoints
    where running ``alembic upgrade head`` as a shell command is inconvenient
    (e.g. inside a Docker ENTRYPOINT).  For normal development, prefer the
    CLI: ``uv run alembic upgrade head``.
    """
    from alembic import command
    from alembic.config import Config

    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")
