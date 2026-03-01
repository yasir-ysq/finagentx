.PHONY: help install db-bootstrap db-migrate db-migration db-downgrade db-history db-current db-check db-stamp api worker flower dev dev-flower up up-flower down check-redis check-postgres stop-api restart-api inspect-index jupyter stop-jupyter run-notebook docker-build docker-up docker-up-flower docker-down docker-logs docker-ps docker-clean docker-shell

# Common shell setup
SHELL := /bin/bash
SHELLFLAGS := -lc
LOADENV := set -euo pipefail; set -a; [ -f .env ] && source .env; set +a; export PYTHONPATH="$${PWD}/src:$${PYTHONPATH:-}"
CELERY := uv run celery -A workers.celery_app
API_CMD := uv run uvicorn api.main:app --reload
WORKER_CMD := $(CELERY) worker --loglevel=info

help:
	@echo "Targets:"
	@echo "  install        Install dependencies via uv"
	@echo "  db-bootstrap   Create app DB user and database (idempotent, needs PG superuser)"
	@echo "  db-migrate     Run Alembic migrations (upgrade to head)"
	@echo "  db-migration   Autogenerate a new Alembic migration (pass m=\"description\")"
	@echo "  db-downgrade   Downgrade one migration (pass rev=<target> to go further)"
	@echo "  db-history     Show Alembic migration history"
	@echo "  db-current     Show current Alembic revision in the database"
	@echo "  db-check       Check if models are in sync with the database (no pending changes)"
	@echo "  db-stamp       Stamp the database at head without running migrations"
	@echo "  api            Run FastAPI (uvicorn) with reload"
	@echo "  restart-api    Restart FastAPI (kills anything on :8000, then runs api)"
	@echo "  worker         Run Celery worker"
	@echo "  flower         Run Flower (Celery monitoring UI)"
	@echo "  dev            Run API + worker (2 processes)"
	@echo "  dev-flower     Run API + worker + flower (3 processes)"
	@echo "  up             Run full local stack (Redis + Postgres checks + migrations + API + worker)"
	@echo "  up-flower      Run full local stack (Redis + Postgres checks + migrations + API + worker + flower)"
	@echo "  down           Stop API/worker/flower and attempt to stop Redis/Postgres (brew services)"
	@echo "  inspect-index  Show FAISS index summary (vector count, filenames, chunk previews)"
	@echo "  start-jupyter  Start Jupyter notebook server"
	@echo "  stop-jupyter   Stop Jupyter notebook server"
	@echo "  run-notebook   Execute explore_index.ipynb and save output in-place (pass nb=<path> to override)"
	@echo ""
	@echo "Docker:"
	@echo "  docker-build     Build Docker images"
	@echo "  docker-up        Start all services (Postgres, Redis, API, Worker)"
	@echo "  docker-up-flower Start all services + Flower monitoring"
	@echo "  docker-down      Stop and remove all containers"
	@echo "  docker-logs      Tail logs from all services (pass s=<service> for one)"
	@echo "  docker-ps        Show running containers"
	@echo "  docker-clean     Stop containers, remove volumes and images"
	@echo "  docker-shell     Open a shell in the API container"

install:
	uv sync

db-bootstrap:
	@bash -lc '$(LOADENV); uv run python scripts/bootstrap_db.py'

db-migrate:
	@bash -lc '$(LOADENV); uv run alembic upgrade head'

db-migration:
	@bash -lc '$(LOADENV); uv run alembic revision --autogenerate -m "$(or $(m),auto)"'

db-downgrade:
	@bash -lc '$(LOADENV); uv run alembic downgrade $(or $(rev),-1)'

db-history:
	@bash -lc '$(LOADENV); uv run alembic history --verbose'

db-current:
	@bash -lc '$(LOADENV); uv run alembic current'

db-check:
	@bash -lc '$(LOADENV); uv run alembic check'

db-stamp:
	@bash -lc '$(LOADENV); uv run alembic stamp head'

api:
	@bash -lc '$(LOADENV); $(API_CMD)'

stop-api:
	@pids=$$(lsof -ti tcp:8000 2>/dev/null || true); \
	if [ -n "$$pids" ]; then echo "Stopping FastAPI (pids: $$pids)"; kill $$pids 2>/dev/null || true; sleep 1; \
	else echo "FastAPI: no process found on :8000"; fi

restart-api: stop-api
	$(MAKE) api

worker:
	@bash -lc '$(LOADENV); $(WORKER_CMD)'

flower:
	@bash -lc '$(LOADENV); $(CELERY) flower'

check-redis:
	@bash -lc 'set -euo pipefail; \
	redis_ok() { command -v redis-cli >/dev/null 2>&1 && redis-cli ping >/dev/null 2>&1; }; \
	if redis_ok; then echo "Redis: OK"; exit 0; fi; \
	if command -v brew >/dev/null 2>&1 && brew list redis >/dev/null 2>&1; then \
		echo "Redis: not reachable; attempting to start via brew services..."; \
		brew services start redis || true; sleep 1; \
		if redis_ok; then echo "Redis: OK"; exit 0; fi; \
		echo "Redis: brew services start did not make Redis reachable."; \
		brew services list | sed -n "1p;/redis/p" || true; \
	fi; \
	echo ""; echo "Redis: NOT running."; echo ""; echo "Install/start options:"; \
	echo "  - Homebrew: brew install redis && brew services start redis"; \
	echo "  - Foreground: redis-server"; \
	echo "  - Docker: docker run --rm -p 6379:6379 redis:7"; echo ""; echo "Then re-run: make up"; \
	exit 1'

check-postgres:
	@bash -lc '$(LOADENV); \
	host="localhost"; port="5432"; db=""; \
	if [ -n "$${DATABASE_URL:-}" ]; then \
		parsed="$$(uv run python -c "import os; from urllib.parse import urlparse; u=urlparse(os.environ.get('\''DATABASE_URL'\'','\'''\'')); print(u.hostname or '\''localhost'\'', u.port or 5432, (u.path or '\'\'').lstrip('\''/'\''))")"; \
		read -r host port db <<<"$$parsed"; \
	fi; \
	pg_isready_cmd="pg_isready"; \
	if ! command -v pg_isready >/dev/null 2>&1; then \
		for p in /opt/homebrew/opt/postgresql@{18,17,16,15}/bin /usr/local/opt/postgresql@{18,17,16,15}/bin; do \
			[ -x "$$p/pg_isready" ] && pg_isready_cmd="$$p/pg_isready" && break; \
		done; \
	fi; \
	check_ready() { "$$pg_isready_cmd" -h "$$host" -p "$$port" $${db:+-d "$$db"} >/dev/null 2>&1; }; \
	if check_ready; then echo "Postgres: OK"; exit 0; fi; \
	if command -v brew >/dev/null 2>&1; then \
		for cand in postgresql@18 postgresql@17 postgresql@16 postgresql@15 postgresql; do \
			if brew list "$$cand" >/dev/null 2>&1; then \
				echo "Postgres: not reachable; attempting to start via brew services ($$cand)..."; \
				brew services start "$$cand" || true; sleep 3; \
				if check_ready; then echo "Postgres: OK"; exit 0; fi; \
				echo "Postgres: brew services start did not make Postgres reachable."; \
				brew services list | sed -n "1p;/postgres/p" || true; break; \
			fi; \
		done; \
	fi; \
	echo ""; echo "Postgres: NOT reachable on $$host:$$port."; echo ""; echo "Install/start options:"; \
	echo "  - Homebrew: brew install postgresql@18 && brew services start postgresql@18"; \
	echo "  - Docker: docker run --rm -p 5432:5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=finagentx_developer postgres:18"; \
	echo ""; echo "Also ensure DATABASE_URL is set (example):"; \
	echo "  export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finagentx_developer"; echo ""; echo "Then re-run: make up"; \
	exit 1'

dev:
	@bash -lc '$(LOADENV); \
	$(API_CMD) & api_pid=$$!; $(WORKER_CMD) & worker_pid=$$!; \
	trap "kill $$api_pid $$worker_pid 2>/dev/null || true" INT TERM EXIT; wait'

dev-flower:
	@bash -lc '$(LOADENV); \
	$(API_CMD) & api_pid=$$!; $(WORKER_CMD) & worker_pid=$$!; $(CELERY) flower & flower_pid=$$!; \
	trap "kill $$api_pid $$worker_pid $$flower_pid 2>/dev/null || true" INT TERM EXIT; wait'

up: check-redis check-postgres db-migrate dev

up-flower: check-redis check-postgres db-migrate dev-flower

down:
	@echo "Stopping API (port :8000)..."; \
	pids=$$(lsof -ti tcp:8000 2>/dev/null || true); [ -n "$$pids" ] && kill $$pids 2>/dev/null || true; \
	echo "Stopping Celery/Flower (best-effort)..."; \
	pkill -f "celery -A workers.celery_app" 2>/dev/null || true; \
	pkill -f "uvicorn api.main:app" 2>/dev/null || true; \
	if command -v brew >/dev/null 2>&1; then \
		echo "Stopping brew services (best-effort)..."; \
		brew services stop redis >/dev/null 2>&1 || true; \
		brew services stop postgresql@18 >/dev/null 2>&1 || true; \
	fi; echo "Done."

inspect-index:
	@bash -lc '$(LOADENV); uv run python scripts/inspect_index.py'

start-jupyter:
	@bash -lc '$(LOADENV); uv run jupyter notebook notebooks/'

stop-jupyter:
	@pids=$$(lsof -ti tcp:8888 2>/dev/null || true); \
	if [ -n "$$pids" ]; then echo "Stopping Jupyter (pids: $$pids)"; kill $$pids 2>/dev/null || true; \
	else echo "Jupyter: no process found on :8888"; fi

run-notebook:
	@bash -lc '$(LOADENV); \
	NB="$(or $(nb),notebooks/explore_index.ipynb)"; \
	echo "Executing $$NB ..."; \
	uv run jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=120 --inplace "$$NB"; \
	echo "✅ $$NB executed successfully."'

# ════════════════════════════════════════════════════════════
# Docker targets
# ════════════════════════════════════════════════════════════

docker-env:
	@if [ ! -f .env.docker ]; then \
		echo "Creating .env.docker from .env.docker.example …"; \
		cp .env.docker.example .env.docker; \
	fi

docker-build: docker-env
	docker compose build

docker-up: docker-env
	docker compose up -d --build

docker-up-flower: docker-env
	docker compose --profile flower up -d --build

docker-down:
	docker compose --profile flower down

docker-logs:
	docker compose logs -f $(s)

docker-ps:
	docker compose ps -a

docker-clean:
	docker compose --profile flower down -v --rmi local

docker-shell:
	docker compose exec api /bin/sh

