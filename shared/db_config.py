"""Shared database configuration utilities.

This module provides common database configuration functions used by both
the main API and connector services to avoid code duplication.
"""

from __future__ import annotations

from pathlib import Path


def read_secret_file(file_path: str | None) -> str:
    """Read a secret from a file if the path exists.

    This follows the Docker secrets convention where sensitive values are
    stored in files (e.g., /run/secrets/pg_password) rather than environment
    variables.

    Args:
        file_path: Path to the secret file, or None

    Returns:
        The secret content (stripped of whitespace), or empty string if file
        doesn't exist or path is None
    """
    if file_path and Path(file_path).is_file():
        return Path(file_path).read_text().strip()
    return ""


def build_database_url(
    user: str,
    password: str,
    host: str,
    port: int,
    database: str,
) -> str:
    """Build a PostgreSQL database URL from components.

    Args:
        user: Database username
        password: Database password
        host: Database host (e.g., 'postgres', 'localhost')
        port: Database port (typically 5432)
        database: Database name

    Returns:
        PostgreSQL connection URL in the format:
        postgresql://user:password@host:port/database
    """
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def resolve_password_from_file(
    password: str,
    password_file: str | None,
) -> str:
    """Resolve database password, preferring file if set.

    This implements the *_FILE convention used by Docker secrets and cloud
    secret managers. If a password file path is provided and exists, its
    content is used. Otherwise, falls back to the direct password value.

    Args:
        password: Direct password value (from environment variable)
        password_file: Path to password file (Docker secrets)

    Returns:
        The resolved password (from file if available, otherwise direct value)
    """
    file_password = read_secret_file(password_file)
    return file_password if file_password else password
