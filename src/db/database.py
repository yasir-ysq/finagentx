"""Database connection and session management."""
import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

from src.logging_config import get_logger

logger = get_logger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Create a .env file (or export DATABASE_URL) "
        "and restart the API/worker."
    )

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

logger.info("database_engine_created", url=DATABASE_URL.split("@")[-1])


@event.listens_for(engine, "connect")
def _on_connect(dbapi_connection, connection_record):
    logger.debug("db_connection_opened")


@event.listens_for(engine, "checkout")
def _on_checkout(dbapi_connection, connection_record, connection_proxy):
    logger.debug("db_connection_checked_out")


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
    logger.info("alembic_upgrade_started")
    command.upgrade(alembic_cfg, "head")
    logger.info("alembic_upgrade_completed")
