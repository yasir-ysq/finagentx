# FinAgentX Connectors Makefile
# ============================================================
# This Makefile provides commands for the connector service.
# Most commands run via Docker using the dedicated connector image.
# ============================================================

.PHONY: help install build db-migrate db-migration db-downgrade db-history db-current db-check db-stamp sync-drive sync-calendar clean test

# ── Docker Compose shorthand (must run from repo root) ─────────
SHELL    := /bin/bash
REPO_ROOT = $(shell dirname $(CURDIR))
DC        = cd $(REPO_ROOT) && docker compose --profile connector
RUN       = $(DC) run --rm connector

# Default target
help:
	@echo "FinAgentX Connectors - Available commands:"
	@echo ""
	@echo "Setup:"
	@echo "  build            Build connector Docker image"
	@echo "  install          Install dependencies (local dev)"
	@echo ""
	@echo "Database:"
	@echo "  db-migrate       Run database migrations"
	@echo "  db-migration     Create new migration (local)"
	@echo "  db-downgrade     Downgrade one migration"
	@echo "  db-history       Show migration history"
	@echo "  db-current       Show current revision"
	@echo "  db-check         Check model sync"
	@echo ""
	@echo "Google Drive:"
	@echo "  sync-drive       Sync Google Drive"
	@echo "  list-drive-files List Drive files"
	@echo "  list-drive-folders List Drive folders"
	@echo ""
	@echo "Google Calendar:"
	@echo "  sync-calendar    Sync Google Calendar"
	@echo "  list-calendars   List calendars"
	@echo ""
	@echo "Utility:"
	@echo "  status           Show configuration status"
	@echo "  clean            Clean up temporary files"
	@echo "  test             Run tests"
	@echo ""
	@echo "Examples:"
	@echo "  make build                    # Build the connector image"
	@echo "  make db-migrate               # Run migrations"
	@echo "  make sync-drive c=creds.json  # Sync with credentials"

# ── Setup ─────────────────────────────────────────────────────

build:
	@echo "Building connector Docker image..."
	$(DC) build connector

install:
	@echo "Installing dependencies (local dev)..."
	uv sync

# ── Database Operations ───────────────────────────────────────

db-migrate:
	@echo "Running database migrations..."
	$(RUN) python -m alembic upgrade head

db-downgrade:
	@echo "Downgrading migration..."
	@read -p "Enter revision (default: -1): " rev; \
	$(RUN) python -m alembic downgrade $${rev:--1}

db-history:
	@echo "Showing migration history..."
	$(RUN) python -m alembic history --verbose

db-current:
	@echo "Showing current migration..."
	$(RUN) python -m alembic current

db-check:
	@echo "Checking model sync..."
	$(RUN) python -m alembic check

db-migration:
	@echo "Creating new migration (local)..."
	@read -p "Enter migration message: " msg; \
	uv run python -m alembic revision --autogenerate -m "$$msg"

db-stamp:
	@echo "Stamping database at head..."
	$(RUN) python -m alembic stamp head

# ── Google Drive Operations ───────────────────────────────────

sync-drive:
	@echo "Syncing Google Drive..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors drive sync --credentials "$(c)"; \
	else \
		$(RUN) python -m connectors drive sync; \
	fi

list-drive-files:
	@echo "Listing Google Drive files..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors drive list-files --credentials "$(c)"; \
	else \
		$(RUN) python -m connectors drive list-files; \
	fi

list-drive-folders:
	@echo "Listing Google Drive folders..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors drive list-folders --credentials "$(c)"; \
	else \
		$(RUN) python -m connectors drive list-folders; \
	fi

# ── Google Calendar Operations ────────────────────────────────

sync-calendar:
	@echo "Syncing Google Calendar..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors calendar sync --credentials "$(c)"; \
	elif [ -n "$(calendar_id)" ]; then \
		$(RUN) python -m connectors calendar sync --calendar-id "$(calendar_id)"; \
	else \
		$(RUN) python -m connectors calendar sync; \
	fi

list-calendars:
	@echo "Listing Google Calendars..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors calendar list-calendars --credentials "$(c)"; \
	else \
		$(RUN) python -m connectors calendar list-calendars; \
	fi

# ── Utility Commands ──────────────────────────────────────────

status:
	@echo "Connector status:"
	$(RUN) python -m connectors status

clean:
	@echo "Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.log" -delete 2>/dev/null || true

test:
	@echo "Running tests..."
	$(RUN) python -m pytest tests/ -v

test-coverage:
	@echo "Running tests with coverage..."
	$(RUN) python -m pytest tests/ --cov=connectors --cov-report=html --cov-report=term

# ── Local Development ─────────────────────────────────────────

dev-setup:
	@echo "Setting up local development..."
	uv sync
	@echo "Done! Run 'make db-migrate' to apply migrations."

lint:
	@echo "Running linter..."
	uv run ruff check .
	uv run ruff format --check .

format:
	@echo "Formatting code..."
	uv run ruff format .
