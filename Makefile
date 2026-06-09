.PHONY: help init-secrets env \
	build up up-flower connector-up down logs ps clean shell restart \
       db-bootstrap db-migrate db-migration db-downgrade db-history db-current db-check db-stamp \
       start-api status \
       inspect-index token pull-ollama-llama3 \
       lint format check \
	connector-build connector-db-migrate connector-google-oauth-setup connector-sync-drive connector-sync-calendar

# ── Docker Compose shorthand helper ─────────────────────────────
SHELL := /bin/bash
DC    := docker compose
# Run a one-off container (skips the entrypoint migration step)
RUN   := $(DC) run --rm -e RUN_MIGRATIONS=false api

help:
	@echo ""
	@echo "Setup"
	@echo "  init-secrets   Check that secrets/ exists (fail otherwise)"
	@echo "  env            Check that .env exists (fail otherwise)"
	@echo ""
	@echo "Docker"
	@echo "  build          Build Docker images"
	@echo "  up             Build and start services (without migrations)"
	@echo "  start-api      Start API service with migrations (after db setup)"
	@echo "  up-flower      Start all services with migrations (production-like)"
	@echo "  connector-up   Start all services + Connector with migrations"
	@echo "  down           Stop and remove all containers"
	@echo "  restart        Rebuild and restart all services"
	@echo "  logs           Tail logs (pass s=<service> for one service)"
	@echo "  ps             Show running containers"
	@echo "  status         Check health status of all services"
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
	@echo "  inspect-index        Show FAISS index summary"
	@echo "  pull-ollama-llama3  Pull llama3 model for ollama service"
	@echo ""
	@echo "OAuth2 / Keycloak"
	@echo "  token          Get an access token from Keycloak (client credentials)"
	@echo ""
	@echo "Code Quality (runs in Docker)"
	@echo "  lint              Run ruff linter (with auto-fix)"
	@echo "  format            Run ruff formatter"
	@echo "  check             Run all pre-commit hooks on all files"
	@echo ""
	@echo "Connectors (see connectors/Makefile for more)"
	@echo "  connector-build   Build connector Docker image"
	@echo "  connector-db-migrate Run connector database migrations"
	@echo "  connector-google-oauth-setup Setup Google OAuth tokens (pass email=you@example.com)"
	@echo "  connector-sync-drive Sync Google Drive (pass email=you@example.com)"
	@echo "  connector-sync-calendar Sync Google Calendar (pass email=you@example.com)"
	@echo ""

# ── Setup ─────────────────────────────────────────────────

init-secrets:
	@if [ ! -d secrets ]; then \
		echo "ERROR: secrets/ directory not found."; \
		echo "Run: cp -r secrets.example secrets"; \
		exit 1; \
	fi

env:
	@if [ ! -f .env ]; then \
		echo "ERROR: .env file not found."; \
		echo "Run: cp .env.example .env"; \
		exit 1; \
	fi

# ── Docker ────────────────────────────────────────────────
build: env init-secrets
	$(DC) build

up: env init-secrets
	RUN_MIGRATIONS=false $(DC) up -d --build

# Full setup: start services, bootstrap DB, run migrations, pull LLM model, restart API
setup: up
	@echo "Waiting for services to be healthy..."
	@sleep 5
	@echo "Bootstrapping database..."
	@$(MAKE) db-bootstrap
	@echo "Running migrations..."
	@$(MAKE) db-migrate
	@echo "Pulling Ollama llama3 model..."
	@$(MAKE) pull-ollama-llama3
	@echo "Restarting API with migrations enabled..."
	@$(DC) restart api
	@echo "Setup complete!"

# Start API with migrations (after database is ready)
start-api:
	RUN_MIGRATIONS=true $(DC) up -d --build api

up-flower: env init-secrets
	RUN_MIGRATIONS=true $(DC) --profile flower up -d --build

connector-up: env init-secrets
	RUN_MIGRATIONS=true $(DC) --profile connector up -d --build

down:
	$(DC) --profile flower --profile connector down

restart: down up

logs:
	$(DC) logs -f $(s)

ps:
	$(DC) ps -a

clean:
	$(DC) --profile flower --profile connector down -v --rmi local

shell:
	$(DC) exec api /bin/sh

# ── Status Checks ─────────────────────────────────────────────
status:
	@echo "=== FinAgentX Service Status ==="
	@echo ""
	@echo "[API]"
	@curl -sf http://localhost:8000/health > /dev/null && echo "✓ API is healthy" || echo "✗ API is unhealthy"
	@echo ""
	@echo "[PostgreSQL]"
	@$(DC) exec -T postgres pg_isready -U $${POSTGRES_USER:-postgres} -d $${POSTGRES_DB:-finagentx} > /dev/null 2>&1 && echo "✓ PostgreSQL is healthy" || echo "✗ PostgreSQL is unhealthy"
	@echo ""
	@echo "[Redis]"
	@$(DC) exec -T redis redis-cli ping > /dev/null 2>&1 && echo "✓ Redis is healthy" || echo "✗ Redis is unhealthy"
	@echo ""
	@echo "[Ollama]"
	@$(DC) exec -T ollama ollama list > /dev/null 2>&1 && echo "✓ Ollama is healthy" || echo "✗ Ollama is unhealthy"
	@echo ""
	@echo "[Keycloak]"
	@curl -sf http://localhost:8080/health/ready > /dev/null 2>&1 && echo "✓ Keycloak is healthy" || echo "✗ Keycloak is unhealthy"
	@echo ""
	@echo "[Connector]"
	@$(DC) --profile connector run --rm connector python -m connectors status > /dev/null 2>&1 && echo "✓ Connector is configured" || echo "✗ Connector is not configured"
	@echo ""
	@echo "=== All Services Checked ==="

# ── Database (runs inside the API container) ────────────────────────
db-bootstrap:	# Create app DB user and database (idempotent)
	$(RUN) python scripts/bootstrap_db.py

db-migrate:	# Run Alembic migrations (upgrade to head)
	$(RUN) alembic upgrade head

# Bind-mount alembic/versions so the generated file appears on the host
db-migration:	# Autogenerate a new migration (pass m="desc")
	$(DC) run --rm -e RUN_MIGRATIONS=false \
		-v "$$(pwd)/alembic/versions:/app/alembic/versions" \
		api alembic revision --autogenerate -m "$(or $(m),auto)"

db-downgrade:	# Downgrade one migration (pass rev=<target> to go further)
	$(RUN) alembic downgrade $(or $(rev),-1)

db-history:	# Show Alembic migration history
	$(RUN) alembic history --verbose

db-current:	# Show current Alembic revision in the database
	$(RUN) alembic current

db-check:	# Check if models are in sync with the database
	$(RUN) alembic check

db-stamp:	# Stamp the database at head without running migrations
	$(RUN) alembic stamp head

# ── Utilities ─────────────────────────────────────────────
inspect-index:
	$(RUN) python scripts/inspect_index.py

pull-ollama-llama3:
	@echo "Pulling llama3 model..."
	docker exec ollama ollama pull llama3

# ── Code Quality (runs in Docker) ─────────────────────
lint:
	$(RUN) ruff check --fix src/ scripts/ tests/

format:
	$(RUN) ruff format src/ scripts/ tests/

check:
	$(RUN) pre-commit run --all-files

# ── Connectors (wrappers — logic lives in connectors/Makefile) ───────
connector-build:
	$(MAKE) -C connectors build

connector-db-migrate:
	$(MAKE) -C connectors db-migrate

connector-google-oauth-setup:
	$(MAKE) -C connectors google-oauth-setup email="$(email)" provider="$(provider)"

connector-sync-drive:
	$(MAKE) -C connectors sync-drive email="$(email)"

connector-sync-calendar:
	$(MAKE) -C connectors sync-calendar email="$(email)"

# ── OAuth2 / Keycloak ─────────────────────────────────
# Fetch an access token using the client-credentials grant.
# Reads client secret from secrets/oauth2_client_secret.txt (same as the app).
# Ensure Docker is running and Keycloak is healthy before using this command
-include .env
export
token:
	@curl -s -X POST "$(KEYCLOAK_EXTERNAL_URL)/realms/$(KEYCLOAK_REALM)/protocol/openid-connect/token" \
		-d "grant_type=client_credentials" \
		-d "client_id=$(OAUTH2_CLIENT_ID)" \
		-d "client_secret=$$(cat secrets/oauth2_client_secret.txt)" | python3 -m json.tool
