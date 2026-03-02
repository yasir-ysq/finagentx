.PHONY: help install init-secrets env \
       build up up-flower down logs ps clean shell restart \
       db-bootstrap db-migrate db-migration db-downgrade db-history db-current db-check db-stamp \
       inspect-index

# ── Docker Compose shorthand ─────────────────────────────
SHELL := /bin/bash
DC    := docker compose
# Run a one-off container (skips the entrypoint migration step)
RUN   := $(DC) run --rm -e RUN_MIGRATIONS=false api

help:
	@echo ""
	@echo "Setup"
	@echo "  install        Install Python dependencies locally via uv (IDE support)"
	@echo "  init-secrets   Create secrets/ from secrets.example/ (idempotent)"
	@echo "  env            Create .env from .env.example if missing"
	@echo ""
	@echo "Docker"
	@echo "  build          Build Docker images"
	@echo "  up             Start all services (Postgres, Redis, API, Worker)"
	@echo "  up-flower      Start all services + Flower monitoring"
	@echo "  down           Stop and remove all containers"
	@echo "  restart        Rebuild and restart all services"
	@echo "  logs           Tail logs (pass s=<service> for one service)"
	@echo "  ps             Show running containers"
	@echo "  clean          Stop containers, remove volumes and images"
	@echo "  shell          Open a shell in the API container"
	@echo ""
	@echo "Database (runs inside the API container)"
	@echo "  db-bootstrap   Create app DB user and database (idempotent)"
	@echo "  db-migrate     Run Alembic migrations (upgrade to head)"
	@echo "  db-migration   Autogenerate a new migration (pass m=\"desc\")"
	@echo "  db-downgrade   Downgrade one migration (pass rev=<target> to go further)"
	@echo "  db-history     Show Alembic migration history"
	@echo "  db-current     Show current Alembic revision in the database"
	@echo "  db-check       Check if models are in sync with the database"
	@echo "  db-stamp       Stamp the database at head without running migrations"
	@echo ""
	@echo "Utilities"
	@echo "  inspect-index  Show FAISS index summary"

# ── Setup ─────────────────────────────────────────────────
install:
	uv sync

init-secrets:
	@if [ ! -d secrets ]; then \
		echo "Creating secrets/ from secrets.example/ …"; \
		cp -r secrets.example secrets; \
		echo "Done. Edit files in secrets/ to set real values."; \
	else \
		echo "secrets/ already exists — skipping."; \
	fi

env:
	@if [ ! -f .env ]; then \
		echo "Creating .env from .env.example …"; \
		cp .env.example .env; \
		echo "Done. Edit .env to customise your settings."; \
	else \
		echo ".env already exists — skipping."; \
	fi

# ── Docker ────────────────────────────────────────────────
build: env init-secrets
	$(DC) build

up: env init-secrets
	$(DC) up -d --build

up-flower: env init-secrets
	$(DC) --profile flower up -d --build

down:
	$(DC) --profile flower down

restart: down up

logs:
	$(DC) logs -f $(s)

ps:
	$(DC) ps -a

clean:
	$(DC) --profile flower down -v --rmi local

shell:
	$(DC) exec api /bin/sh

# ── Database ──────────────────────────────────────────────
db-bootstrap:
	$(RUN) python scripts/bootstrap_db.py

db-migrate:
	$(RUN) alembic upgrade head

# Bind-mount alembic/versions so the generated file appears on the host
db-migration:
	$(DC) run --rm -e RUN_MIGRATIONS=false \
		-v "$$(pwd)/alembic/versions:/app/alembic/versions" \
		api alembic revision --autogenerate -m "$(or $(m),auto)"

db-downgrade:
	$(RUN) alembic downgrade $(or $(rev),-1)

db-history:
	$(RUN) alembic history --verbose

db-current:
	$(RUN) alembic current

db-check:
	$(RUN) alembic check

db-stamp:
	$(RUN) alembic stamp head

# ── Utilities ─────────────────────────────────────────────
inspect-index:
	$(RUN) python scripts/inspect_index.py

