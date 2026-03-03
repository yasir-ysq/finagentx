#!/usr/bin/env python3

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


def _secret(env_var: str, default: str = "") -> str:
    """Read *env_var* checking ``{env_var}_FILE`` first (Docker secrets)."""
    file_path = os.getenv(f"{env_var}_FILE")
    if file_path:
        p = Path(file_path)
        if p.is_file():
            return p.read_text().strip()
    return os.getenv(env_var, default)


def _connect_as_superuser(dbname: str, host: str, port: str, user: str, password: str):
    conn = psycopg2.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        dbname=dbname,
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    return conn


def _database_exists(cur, dbname: str) -> bool:
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
    return cur.fetchone() is not None


def _role_exists(cur, role: str) -> bool:
    cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
    return cur.fetchone() is not None


def reset(yes: bool, confirm: str | None, no_prompt: bool) -> None:
    finagentx_env = _env("FINAGENTX_ENV", "developer").lower()
    if finagentx_env != "developer":
        print(
            "ERROR: Refusing to run reset outside local development. "
            f"FINAGENTX_ENV is '{finagentx_env}'."
        )
        sys.exit(1)

    pg_superuser = os.getenv("PG_SUPERUSER", "finagentx_app_user")
    pg_superuser_password = _secret("PG_SUPERUSER_PASSWORD")
    pg_host = _env("PG_HOST", "postgres")
    pg_port = _env("PG_PORT", "5432")

    if pg_host not in {"localhost", "127.0.0.1", "::1", "postgres"}:
        print(
            "ERROR: Refusing to run reset against a non-local Postgres host. "
            f"PG_HOST is '{pg_host}'."
        )
        sys.exit(1)

    app_db_user = _env("APP_DB_USER", "finagentx_app_user")

    db_name = f"finagentx_{finagentx_env}"
    if db_name != "finagentx_developer":
        print(f"ERROR: Refusing to run reset for unexpected database '{db_name}'.")
        sys.exit(1)

    print(f"{'=' * 60}")
    print("  finagentx DB reset")
    print(f"  env         : {finagentx_env}")
    print(f"  database    : {db_name}")
    print(f"  app user    : {app_db_user}")
    print(f"  pg host     : {pg_host}:{pg_port}")
    print(f"  pg superuser: {pg_superuser}")
    print(f"{'=' * 60}")

    planned = [
        f"DROP DATABASE IF EXISTS {db_name}",
        f"DROP ROLE IF EXISTS {app_db_user}",
    ]

    if not yes:
        print("Planned actions:")
        for item in planned:
            print(f"  - {item}")
        print()
        print(f"Re-run with --yes --confirm {db_name} to execute.")
        return

    if confirm != db_name:
        print(
            "ERROR: Missing/incorrect confirmation. "
            f"Pass --confirm {db_name} to proceed."
        )
        sys.exit(1)

    if not no_prompt:
        if not sys.stdin.isatty():
            print(
                "ERROR: Refusing to run without an interactive terminal. "
                "Re-run with --no-prompt only if you understand the risk."
            )
            sys.exit(1)

        print("\n" + "!" * 60)
        print("WARNING: DESTRUCTIVE OPERATION")
        print(f"You are about to DROP the development DATABASE '{db_name}'.")
        print(f"This will also DROP the role '{app_db_user}' if it exists.")
        print("THIS ACTION CANNOT BE UNDONE.")
        print("!" * 60 + "\n")

        typed = input(
            f"Enter the database name '{db_name}' again to confirm: "
        ).strip()
        if typed != db_name:
            print("ERROR: Confirmation did not match. Aborting.")
            sys.exit(1)

    conn = _connect_as_superuser(
        dbname="postgres",
        host=pg_host,
        port=pg_port,
        user=pg_superuser,
        password=pg_superuser_password,
    )
    cur = conn.cursor()

    if _database_exists(cur, db_name):
        cur.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (db_name,),
        )
        cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(db_name)))
        print(f"[OK]  Dropped database '{db_name}'.")
    else:
        print(f"[OK]  Database '{db_name}' does not exist — skipping.")

    if _role_exists(cur, app_db_user):
        cur.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(app_db_user)))
        print(f"[OK]  Dropped role '{app_db_user}'.")
    else:
        print(f"[OK]  Role '{app_db_user}' does not exist — skipping.")

    cur.close()
    conn.close()

    print()
    print("Reset operation completed successfully.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--confirm")
    parser.add_argument("--no-prompt", action="store_true")
    args = parser.parse_args()

    try:
        reset(yes=args.yes, confirm=args.confirm, no_prompt=args.no_prompt)
    except psycopg2.OperationalError as exc:
        print(f"\nERROR: Could not connect to PostgreSQL.\n  {exc}")
        print("Ensure PostgreSQL is running and the superuser credentials are correct.")
        sys.exit(1)


if __name__ == "__main__":
    main()
