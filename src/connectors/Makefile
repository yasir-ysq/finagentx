# FinAgentX Connectors Makefile

.PHONY: help install db-init db-migrate db-migration sync-drive sync-calendar clean test

# Default target
help:
	@echo "FinAgentX Connectors - Available commands:"
	@echo ""
	@echo "  install          Install dependencies"
	@echo "  db-init          Initialize database schema"
	@echo "  db-migrate       Run database migrations"
	@echo "  db-migration     Create new database migration"
	@echo "  sync-drive       Sync Google Drive"
	@echo "  sync-calendar    Sync Google Calendar"
	@echo "  clean            Clean up temporary files"
	@echo "  test             Run tests"
	@echo ""
	@echo "Examples:"
	@echo "  make sync-drive c=path/to/credentials.json"
	@echo "  make sync-calendar c=path/to/credentials.json calendar_id=primary"

# Install dependencies
install:
	@echo "Installing dependencies..."
	uv sync

# Database operations
db-init:
	@echo "Initializing database..."
	uv run python -m connectors init-db

db-migrate:
	@echo "Running database migrations..."
	uv run python -m alembic upgrade head

db-migration:
	@echo "Creating new migration..."
	@read -p "Enter migration message: " msg; \
	uv run python -m alembic revision --autogenerate -m "$$msg"

# Sync operations
sync-drive:
	@echo "Syncing Google Drive..."
	@if [ -n "$(c)" ]; then \
		uv run python -m connectors drive sync --credentials "$(c)"; \
	else \
		uv run python -m connectors drive sync; \
	fi

sync-calendar:
	@echo "Syncing Google Calendar..."
	@if [ -n "$(c)" ]; then \
		uv run python -m connectors calendar sync --credentials "$(c)"; \
	else \
		uv run python -m connectors calendar sync; \
	fi
	@if [ -n "$(calendar_id)" ]; then \
		uv run python -m connectors calendar sync --calendar-id "$(calendar_id)"; \
	fi

# List operations
list-drive-folders:
	@echo "Listing Google Drive folders..."
	@if [ -n "$(c)" ]; then \
		uv run python -m connectors drive list-folders --credentials "$(c)"; \
	else \
		uv run python -m connectors drive list-folders; \
	fi

list-calendars:
	@echo "Listing Google Calendars..."
	@if [ -n "$(c)" ]; then \
		uv run python -m connectors calendar list-calendars --credentials "$(c)"; \
	else \
		uv run python -m connectors calendar list-calendars; \
	fi

# Utility commands
status:
	@echo "Connector status:"
	uv run python -m connectors status

clean:
	@echo "Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type f -name "*.pyd" -delete 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.log" -delete 2>/dev/null || true

# Test commands
test:
	@echo "Running tests..."
	uv run python -m pytest tests/ -v

test-coverage:
	@echo "Running tests with coverage..."
	uv run python -m pytest tests/ --cov=connectors --cov-report=html --cov-report=term

# Development helpers
dev-setup: install db-init
	@echo "Development environment setup complete!"

lint:
	@echo "Running linter..."
	ruff check connectors/
	ruff format connectors/

format:
	@echo "Formatting code..."
	ruff format connectors/
