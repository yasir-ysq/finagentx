#!/bin/sh
set -e

# ============================================================
# FinAgentX – Docker Entrypoint
# ============================================================
# Runs Alembic migrations before handing off to the main CMD.
# Only the API container sets RUN_MIGRATIONS=true so migrations
# execute exactly once even when scaling workers.
# ============================================================

echo "FinAgentX entrypoint – starting up…"

# Run database migrations if requested
if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    echo "Running Alembic migrations (upgrade to head)…"
    alembic upgrade head
    echo "Migrations complete."
fi

# Hand off to the CMD passed by docker-compose
exec "$@"
