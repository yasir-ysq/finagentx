"""Alembic environment configuration.

Reads DATABASE_URL from the environment so the same connection string used by
the application is reused for migrations.  No secrets are stored in alembic.ini.
"""

import sys
from pathlib import Path

# Add src directory to Python path so imports work without 'src.' prefix
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from config import settings

# ---------------------------------------------------------------------------
# Alembic Config object - gives access to values in alembic.ini.
# ---------------------------------------------------------------------------
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ---------------------------------------------------------------------------
# Resolve the database URL from the central settings.
# ---------------------------------------------------------------------------
config.set_main_option("sqlalchemy.url", settings.effective_database_url)

# ---------------------------------------------------------------------------
# Import the project's declarative Base so autogenerate can diff models
# against the live schema.  All models must be imported before this point.
# ---------------------------------------------------------------------------
import db.models  # noqa: E402, F401  -- side-effect: registers models on Base
from db.database import Base  # noqa: E402

target_metadata = Base.metadata

# ---------------------------------------------------------------------------
# Migration runners
# ---------------------------------------------------------------------------


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    Configures the context with just a URL (no live Engine), so a DBAPI
    is not required.  Emits SQL to stdout via ``context.execute()``.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table="alembic_version",
        version_table_schema="finagentx",
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    Creates an Engine and associates a connection with the migration
    context.  ``compare_type=True`` ensures column-type changes are
    detected during autogenerate.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            version_table="alembic_version",
            version_table_schema="finagentx",
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
