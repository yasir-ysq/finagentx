# ============================================================
# FinAgentX – Multi-stage Dockerfile
# ============================================================
# Stages:
#   1. builder  – install Python deps via uv into a venv
#   2. runtime  – slim image with only the venv + source code
# ============================================================

# --------------- builder stage ---------------
FROM python:3.12-slim AS builder

# Install uv (fast Python package manager)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Copy dependency metadata first for layer caching
COPY pyproject.toml uv.lock* ./

# Create venv and install production deps only (no dev group)
RUN uv sync --no-dev --frozen || uv sync --no-dev

# --------------- runtime stage ---------------
FROM python:3.12-slim AS runtime

# System deps needed at runtime:
#   - libpq5: psycopg2-binary needs libpq at runtime
#   - curl: health checks
RUN apt-get update && \
    apt-get install -y --no-install-recommends libpq5 curl && \
    rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid appuser --create-home appuser

WORKDIR /app

# Copy the virtualenv from the builder
COPY --from=builder /app/.venv /app/.venv

# Copy application source code
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini ./
COPY scripts/ ./scripts/
COPY docker/entrypoint.sh ./entrypoint.sh

# Make entrypoint executable
RUN chmod +x /app/entrypoint.sh

# Create directories for data volumes
RUN mkdir -p /app/data/uploads /app/data/faiss_index && \
    chown -R appuser:appuser /app

# Put the venv on PATH so `python`, `celery`, `uvicorn`, `alembic` resolve
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

USER appuser

# Default: run the API (overridden by docker-compose per service)
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
