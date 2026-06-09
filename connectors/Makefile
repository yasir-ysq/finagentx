# FinAgentX Connectors Makefile
# ============================================================
# This Makefile provides commands for the connector service.
# Most commands run via Docker using the dedicated connector image.
# ============================================================

.PHONY: help build db-migrate db-migration db-downgrade db-history db-current db-check db-stamp sync-drive sync-calendar clean test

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
	@echo "  sync                 Sync local dependencies with uv"
	@echo "  build                Build connector Docker image"
	@echo "  google-oauth-setup   Set up Google OAuth tokens (run locally)"
	@echo ""
	@echo "Database:"
	@echo "  db-migrate       Run database migrations"
	@echo "  db-migration     Create new migration"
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
	@echo "  make build                                    # Build the connector image"
	@echo "  make google-oauth-setup provider=google_drive email=you@gmail.com  # Set up OAuth"
	@echo "  make db-migrate                               # Run migrations"
	@echo "  make sync-drive email=you@gmail.com           # Sync Drive with OAuth"
	@echo "  make sync-calendar email=you@gmail.com        # Sync Calendar with OAuth"
	@echo "  make sync-drive c=creds.json                  # Sync Drive with service account"

# ── Setup ─────────────────────────────────────────────────────

sync:
	@echo "Syncing connector dependencies with uv..."
	cd $(REPO_ROOT)/connectors && uv sync

build:
	@echo "Building connector Docker image..."
	$(DC) build connector

google-oauth-setup: sync
	@echo "Setting up Google OAuth tokens in PostgreSQL..."
	@if [ -z "$(email)" ]; then \
		echo "Error: Please provide email parameter"; \
		echo "Usage: make google-oauth-setup [provider=google|google_drive|google_calendar] email=your@email.com"; \
		exit 1; \
	fi
	@echo "This will open a browser for Google sign-in."
	@echo "Tokens will be stored in PostgreSQL database."
	@echo ""
	@if [ -n "$(provider)" ]; then \
		cd $(REPO_ROOT)/connectors && uv run python scripts/google_oauth_setup.py --user-email "$(email)" --provider "$(provider)"; \
	else \
		cd $(REPO_ROOT)/connectors && uv run python scripts/google_oauth_setup.py --user-email "$(email)" --provider google; \
	fi


# ── Database Operations ───────────────────────────────────────

db-migrate:
	@echo "Running database migrations..."
	$(RUN) alembic upgrade head

db-downgrade:
	@echo "Downgrading migration..."
	@read -p "Enter revision (default: -1): " rev; \
	$(RUN) alembic downgrade $${rev:--1}

db-history:
	@echo "Showing migration history..."
	$(RUN) alembic history --verbose

db-current:
	@echo "Showing current migration..."
	$(RUN) alembic current

db-check:
	@echo "Checking model sync..."
	$(RUN) alembic check

db-migration:
	@echo "Creating new migration..."
	@read -p "Enter migration message: " msg; \
	$(RUN) -v "$$(pwd)/alembic/versions:/app/connectors/alembic/versions" \
		alembic revision --autogenerate -m "$$msg"

db-stamp:
	@echo "Stamping database at head..."
	$(RUN) alembic stamp head

# ── Google Drive Operations ───────────────────────────────────

sync-drive:
	@echo "Syncing Google Drive..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors drive sync --credentials "$(c)"; \
	elif [ -n "$(email)" ]; then \
		$(RUN) python -m connectors drive sync --user-email "$(email)"; \
	else \
		$(RUN) python -m connectors drive sync; \
	fi

list-drive-files:
	@echo "Listing Google Drive files..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors drive list-files --credentials "$(c)"; \
	elif [ -n "$(email)" ]; then \
		$(RUN) python -m connectors drive list-files --user-email "$(email)"; \
	else \
		$(RUN) python -m connectors drive list-files; \
	fi

list-drive-folders:
	@echo "Listing Google Drive folders..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors drive list-folders --credentials "$(c)"; \
	elif [ -n "$(email)" ]; then \
		$(RUN) python -m connectors drive list-folders --user-email "$(email)"; \
	else \
		$(RUN) python -m connectors drive list-folders; \
	fi

# ── Google Calendar Operations ────────────────────────────────

sync-calendar:
	@echo "Syncing Google Calendar..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors calendar sync --credentials "$(c)"; \
	elif [ -n "$(email)" ] && [ -n "$(calendar_id)" ]; then \
		$(RUN) python -m connectors calendar sync --user-email "$(email)" --calendar-id "$(calendar_id)"; \
	elif [ -n "$(email)" ]; then \
		$(RUN) python -m connectors calendar sync --user-email "$(email)"; \
	elif [ -n "$(calendar_id)" ]; then \
		$(RUN) python -m connectors calendar sync --calendar-id "$(calendar_id)"; \
	else \
		$(RUN) python -m connectors calendar sync; \
	fi

list-calendars:
	@echo "Listing Google Calendars..."
	@if [ -n "$(c)" ]; then \
		$(RUN) python -m connectors calendar list-calendars --credentials "$(c)"; \
	elif [ -n "$(email)" ]; then \
		$(RUN) python -m connectors calendar list-calendars --user-email "$(email)"; \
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


lint:
	@echo "Running linter..."
	$(RUN) ruff check .
	$(RUN) ruff format --check .

format:
	@echo "Formatting code..."
	$(RUN) ruff format .
