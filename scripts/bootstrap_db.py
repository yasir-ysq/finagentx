#!/usr/bin/env python3
"""
Bootstrap the PostgreSQL database and application user.

This script handles infrastructure-level setup that should NOT be managed by
Alembic (which only handles schema migrations within an existing database):

  1. Create the application user (if it doesn't exist).
  2. Create the environment-specific database owned by that user (if it doesn't exist).

The script is idempotent — safe to run multiple times.

Usage
-----
  # Developer setup (runs inside the API container via Makefile)
  make db-bootstrap

  # Stage / Prod (override via env vars)
  FINAGENTX_ENV=stage \
  PG_SUPERUSER=postgres \
  PG_SUPERUSER_PASSWORD=<secret> \
  PG_HOST=my-rds-host.aws.com \
  PG_PORT=5432 \
  APP_DB_USER=finagentx_app_user \
  APP_DB_PASSWORD=<secret> \
    python scripts/bootstrap_db.py

Environment variables
---------------------
  FINAGENTX_ENV          Environment suffix for the database name.
                         Maps to database name: finagentx_<env>
                         Accepted values: developer, stage, prod  (default: developer)

  PG_SUPERUSER           PostgreSQL superuser used to create the user/db
                         (default: finagentx_app_user — matches docker-compose.yml)
  PG_SUPERUSER_PASSWORD  Password for the superuser (reads PG_SUPERUSER_PASSWORD_FILE first)
  PG_HOST                PostgreSQL host (default: postgres — Docker service name)
  PG_PORT                PostgreSQL port (default: 5432)

  APP_DB_USER            Application-level DB user to create (default: finagentx_app_user)
  APP_DB_PASSWORD        Password for the app user (reads APP_DB_PASSWORD_FILE first)

Secrets
-------
  Passwords can be supplied via file-based secrets (Docker secrets convention).
  Set e.g. PG_SUPERUSER_PASSWORD_FILE=./secrets/pg_password.txt and the value
  will be read from that file.  Falls back to the plain env var if *_FILE is
  not set.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# ---------------------------------------------------------------------------
# Secret-file helper (same convention as Docker / cloud secret mounts)
# ---------------------------------------------------------------------------


def _secret(env_var: str, default: str = "") -> str:
    """Read *env_var* checking ``{env_var}_FILE`` first (Docker secrets)."""
    file_path = os.getenv(f"{env_var}_FILE")
    if file_path:
        p = Path(file_path)
        if p.is_file():
            return p.read_text().strip()
    return os.getenv(env_var, default)


# ---------------------------------------------------------------------------
# Configuration (all overridable via environment variables)
# ---------------------------------------------------------------------------

VALID_ENVS = {"developer", "stage", "prod"}

FINAGENTX_ENV = os.getenv("FINAGENTX_ENV", "developer").lower()
if FINAGENTX_ENV not in VALID_ENVS:
    print(f"ERROR: FINAGENTX_ENV must be one of {VALID_ENVS}, got '{FINAGENTX_ENV}'")
    sys.exit(1)

PG_SUPERUSER = os.getenv("PG_SUPERUSER", "finagentx_app_user")
PG_SUPERUSER_PASSWORD = _secret("PG_SUPERUSER_PASSWORD")
PG_HOST = os.getenv("PG_HOST", "postgres")
PG_PORT = os.getenv("PG_PORT", "5432")

APP_DB_USER = os.getenv("APP_DB_USER", "finagentx_app_user")
APP_DB_PASSWORD = _secret("APP_DB_PASSWORD")

DB_NAME = f"finagentx_{FINAGENTX_ENV}"
SCHEMA_NAME = "finagentx"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _connect_as_superuser(dbname: str = "postgres"):
    """Return an autocommit connection to *dbname* as the PG superuser."""
    conn = psycopg2.connect(
        host=PG_HOST,
        port=PG_PORT,
        user=PG_SUPERUSER,
        password=PG_SUPERUSER_PASSWORD,
        dbname=dbname,
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    return conn


def _role_exists(cur, role: str) -> bool:
    cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
    return cur.fetchone() is not None


def _database_exists(cur, dbname: str) -> bool:
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
    return cur.fetchone() is not None


# ---------------------------------------------------------------------------
# Main bootstrap logic
# ---------------------------------------------------------------------------


def bootstrap() -> None:
    print(f"{'=' * 60}")
    print("  finagentx DB bootstrap")
    print(f"  env         : {FINAGENTX_ENV}")
    print(f"  database    : {DB_NAME}")
    print(f"  app user    : {APP_DB_USER}")
    print(f"  pg host     : {PG_HOST}:{PG_PORT}")
    print(f"  pg superuser: {PG_SUPERUSER}")
    print(f"{'=' * 60}")

    conn = _connect_as_superuser()
    cur = conn.cursor()

    # 1. Create application user ------------------------------------------------
    if _role_exists(cur, APP_DB_USER):
        print(f"[OK]  Role '{APP_DB_USER}' already exists — skipping.")
    else:
        cur.execute(
            sql.SQL("CREATE USER {} WITH PASSWORD %s").format(
                sql.Identifier(APP_DB_USER)
            ),
            (APP_DB_PASSWORD,),
        )
        print(f"[OK]  Created role '{APP_DB_USER}'.")

    # 2. Create database --------------------------------------------------------
    if _database_exists(cur, DB_NAME):
        print(f"[OK]  Database '{DB_NAME}' already exists — skipping.")
    else:
        cur.execute(
            sql.SQL(
                "CREATE DATABASE {} WITH OWNER {} ENCODING 'UTF8' TEMPLATE template1"
            ).format(
                sql.Identifier(DB_NAME),
                sql.Identifier(APP_DB_USER),
            )
        )
        print(f"[OK]  Created database '{DB_NAME}' (owner: {APP_DB_USER}).")

    cur.close()
    conn.close()

    print("[DEBUG] About to start schema privilege section...")

    # 3. Grant schema privileges (connect to the new database) ------------------
    print("[DEBUG] Connecting to new database to grant schema privileges...")
    conn = _connect_as_superuser(dbname=DB_NAME)
    cur = conn.cursor()

    print("[DEBUG] Creating finagentx schema...")
    cur.execute(
        sql.SQL("CREATE SCHEMA IF NOT EXISTS {} AUTHORIZATION {}").format(
            sql.Identifier(SCHEMA_NAME),
            sql.Identifier(APP_DB_USER),
        )
    )
    print("[DEBUG] finagentx schema created, setting search_path...")
    cur.execute(
        sql.SQL("ALTER ROLE {} IN DATABASE {} SET search_path = {}, public").format(
            sql.Identifier(APP_DB_USER),
            sql.Identifier(DB_NAME),
            sql.Identifier(SCHEMA_NAME),
        )
    )
    print("[DEBUG] search_path set, granting USAGE and CREATE...")
    cur.execute(
        sql.SQL("GRANT USAGE, CREATE ON SCHEMA {} TO {}").format(
            sql.Identifier(SCHEMA_NAME), sql.Identifier(APP_DB_USER)
        )
    )
    print("[DEBUG] USAGE and CREATE granted, setting default table privileges...")
    cur.execute(
        sql.SQL(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA {} GRANT ALL ON TABLES TO {}"
        ).format(sql.Identifier(SCHEMA_NAME), sql.Identifier(APP_DB_USER))
    )
    print(
        "[DEBUG] Default table privileges set, setting default sequence privileges..."
    )
    cur.execute(
        sql.SQL(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA {} GRANT ALL ON SEQUENCES TO {}"
        ).format(sql.Identifier(SCHEMA_NAME), sql.Identifier(APP_DB_USER))
    )
    print("[DEBUG] finagentx schema setup complete.")

    # Create connectors schema as well
    connectors_schema = "connectors"
    print(f"[DEBUG] Creating connectors schema '{connectors_schema}'...")
    cur.execute(
        sql.SQL("CREATE SCHEMA IF NOT EXISTS {} AUTHORIZATION {}").format(
            sql.Identifier(connectors_schema),
            sql.Identifier(APP_DB_USER),
        )
    )
    print("[DEBUG] Connectors schema created, now granting privileges...")
    cur.execute(
        sql.SQL("GRANT USAGE, CREATE ON SCHEMA {} TO {}").format(
            sql.Identifier(connectors_schema), sql.Identifier(APP_DB_USER)
        )
    )
    print(
        "[DEBUG] Usage and CREATE granted, now setting default privileges for tables..."
    )
    cur.execute(
        sql.SQL(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA {} GRANT ALL ON TABLES TO {}"
        ).format(sql.Identifier(connectors_schema), sql.Identifier(APP_DB_USER))
    )
    print(
        "[DEBUG] Default table privileges set, now setting default privileges for sequences..."
    )
    cur.execute(
        sql.SQL(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA {} GRANT ALL ON SEQUENCES TO {}"
        ).format(sql.Identifier(connectors_schema), sql.Identifier(APP_DB_USER))
    )
    print("[DEBUG] Default sequence privileges set for connectors schema")

    print(
        f"[OK]  Ensured schema '{SCHEMA_NAME}' and granted privileges"
        f" to '{APP_DB_USER}' on '{DB_NAME}'."
    )
    print(
        f"[OK]  Ensured schema '{connectors_schema}' and granted privileges"
        f" to '{APP_DB_USER}' on '{DB_NAME}'."
    )

    cur.close()
    conn.close()

    # Done ----------------------------------------------------------------------
    print()
    print("Bootstrap complete. Next steps:")
    print("  1. Ensure your .env has the DB connection variables set:")
    print(f"       APP_DB_USER={APP_DB_USER}")
    print("       APP_DB_PASSWORD=<password>")
    print(f"       PG_HOST={PG_HOST}")
    print(f"       PG_PORT={PG_PORT}")
    print(f"       FINAGENTX_ENV={FINAGENTX_ENV}")
    print("     (DATABASE_URL is computed automatically from these)")
    print("  2. Run Alembic migrations:  make db-migrate")
    print()


if __name__ == "__main__":
    try:
        bootstrap()
    except psycopg2.OperationalError as exc:
        print(f"\nERROR: Could not connect to PostgreSQL.\n  {exc}")
        print("Ensure PostgreSQL is running and the superuser credentials are correct.")
        sys.exit(1)
