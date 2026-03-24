.PHONY: help install init-secrets env \
       build up up-flower up-connector down logs ps clean shell restart \
       db-bootstrap db-migrate db-migration db-downgrade db-history db-current db-check db-stamp \
       start-api \
       inspect-index token pull-ollama-llama3 \
       lint format check pre-commit-install \
       connector-build connector-migrate

# ── Docker Compose shorthand helper ─────────────────────────────
SHELL := /bin/bash
DC    := docker compose
# Run a one-off container (skips the entrypoint migration step)
RUN   := $(DC) run --rm -e RUN_MIGRATIONS=false api

help:
	@echo ""
	@echo "Setup"
	@echo "  install        Install Python dependencies locally via uv (IDE support)"
	@echo "  init-secrets   Check that secrets/ exists (fail otherwise)"
	@echo "  env            Check that .env exists (fail otherwise)"
	@echo ""
	@echo "Docker"
	@echo "  build          Build Docker images"
	@echo "  up             Start services without migrations (dev setup)"
	@echo "  start-api      Start API service with migrations (after db setup)"
	@echo "  up-flower      Start all services with migrations (production-like)"
	@echo "  up-connector   Start all services + Connector with migrations"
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
	@echo "  inspect-index        Show FAISS index summary"
	@echo "  pull-ollama-llama3  Pull llama3 model for ollama service"
	@echo ""
	@echo "OAuth2 / Keycloak"
	@echo "  token          Get an access token from Keycloak (client credentials)"
	@echo ""
	@echo "Code Quality (runs locally, not in Docker)"
	@echo "  lint              Run ruff linter (with auto-fix)"
	@echo "  format            Run ruff formatter"
	@echo "  check             Run all pre-commit hooks on all files"
	@echo "  pre-commit-install  Install git pre-commit & pre-push hooks"
	@echo ""
	@echo "Connectors (see connectors/Makefile for more)"
	@echo "  connector-build   Build connector Docker image"
	@echo "  connector-migrate Run connector database migrations"
	@echo ""
	@echo "Documentation"
	@echo "  onboard         Show developer onboarding guide"

# ── Setup ─────────────────────────────────────────────────
install: pre-commit-install
	uv sync

init-secrets:
	@if [ ! -d secrets ]; then \
		echo "ERROR: secrets/ directory not found."; \
		echo "Copy secrets.example/ to secrets/ and fill in real values:"; \
		echo "  cp -r secrets.example secrets"; \
		exit 1; \
	fi

env:
	@if [ ! -f .env ]; then \
		echo "ERROR: .env file not found."; \
		echo "Copy .env.example to .env and fill in real values:"; \
		echo "  cp .env.example .env"; \
		exit 1; \
	fi

# ── Docker ────────────────────────────────────────────────
build: env init-secrets
	$(DC) build

up: env init-secrets
	RUN_MIGRATIONS=false $(DC) up -d --build

# Start API with migrations (after database is ready)
start-api:
	RUN_MIGRATIONS=true $(DC) up -d --build api

up-flower: env init-secrets
	RUN_MIGRATIONS=true $(DC) --profile flower up -d --build

up-connector: env init-secrets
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
	@echo "Pulling llama3 model for ollama service..."
	docker exec ollama ollama pull llama3
	@echo "✓ llama3 model pulled successfully"

# ── Code Quality (local, not Docker) ─────────────────────
lint:
	uv run ruff check --fix src/ scripts/ tests/

format:
	uv run ruff format src/ scripts/ tests/

check:
	uv run pre-commit run --all-files

pre-commit-install:
	uv run pre-commit install --install-hooks
	uv run pre-commit install --hook-type pre-push
	@echo "✓ pre-commit and pre-push hooks installed"

# ── Connectors ───────────────────────────────────────
connector-build:
	$(DC) --profile connector build connector

connector-migrate:
	$(DC) --profile connector run --rm connector python -m alembic upgrade head

# ── OAuth2 / Keycloak ─────────────────────────────────
# Fetch an access token using the client-credentials grant.
# Reads client secret from secrets/oauth2_client_secret.txt (same as the app).
-include .env
export
token:
	@echo "Fetching token from: $(KEYCLOAK_EXTERNAL_URL)/realms/$(KEYCLOAK_REALM)/protocol/openid-connect/token"
	@echo "Client ID: $(OAUTH2_CLIENT_ID)"
	@echo "Client Secret: $$(cat secrets/oauth2_client_secret.txt)"
	@echo ""
	@echo "Request:"
	@echo "  POST $(KEYCLOAK_EXTERNAL_URL)/realms/$(KEYCLOAK_REALM)/protocol/openid-connect/token"
	@echo "  grant_type=client_credentials"
	@echo "  client_id=$(OAUTH2_CLIENT_ID)"
	@echo ""
	@echo "Response:"
	@curl -s -X POST \
	  "$(KEYCLOAK_EXTERNAL_URL)/realms/$(KEYCLOAK_REALM)/protocol/openid-connect/token" \
	  -H "Content-Type: application/x-www-form-urlencoded" \
	  -d "grant_type=client_credentials" \
	  -d "client_id=$(OAUTH2_CLIENT_ID)" \
	  -d "client_secret=$$(cat secrets/oauth2_client_secret.txt)" | python3 -m json.tool

# ── Documentation ───────────────────────────────────────────────
onboard:
	@echo ""
	@echo "🎯 Developer Onboarding Guide"
	@echo "=============================="
	@echo ""
	@echo "New to FinAgentX? Start here!"
	@echo ""
	@echo "📖 Quick start:"
	@echo "  1. make install           # Install dependencies"
	@echo "  2. cp .env.example .env   # Configure environment"
	@echo "  3. make up                # Start Docker services (Postgres, Redis, etc.)"
	@echo "  4. make db-bootstrap      # Create database schema (requires running Postgres)"
	@echo "  5. make db-migrate        # Run database migrations"
	@echo "  6. make start-api         # Start API service (now safe with migrations)"
	@echo "  7. make pull-ollama-llama3 # Pull LLM model (one-time)"
	@echo "  8. curl http://localhost:8000/health  # Verify API is working"
	@echo "  9. make help              # See all commands"
	@echo ""
	@echo "📚 Full guide: docs/onboarding.md"
	@echo "🔧 Developer docs: docs/developer.md"
	@echo "🤝 Need help? Ask in #finagentx-dev Slack"
	@echo ""
