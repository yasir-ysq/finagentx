.PHONY: help install api worker flower dev dev-flower up up-flower down check-redis check-postgres stop-api restart-api

help:
	@echo "Targets:"
	@echo "  make install      Install dependencies via uv"
	@echo "  make api          Run FastAPI (uvicorn) with reload"
	@echo "  make restart-api  Restart FastAPI (kills anything on :8000, then runs api)"
	@echo "  make worker       Run Celery worker"
	@echo "  make flower       Run Flower (Celery monitoring UI)"
	@echo "  make dev          Run API + worker (2 processes)"
	@echo "  make dev-flower   Run API + worker + flower (3 processes)"
	@echo "  make up           Run full local stack (Redis + Postgres checks + API + worker)"
	@echo "  make up-flower    Run full local stack (Redis + Postgres checks + API + worker + flower)"
	@echo "  make down         Stop API/worker/flower and attempt to stop Redis/Postgres (brew services)"

install:
	uv sync

api:
	@bash -lc 'set -euo pipefail; \
		set -a; [ -f .env ] && source .env; set +a; \
		uv run uvicorn src.api.main:app --reload'

stop-api:
	@bash -lc 'set -euo pipefail; \
		pids=$$(lsof -ti tcp:8000 2>/dev/null || true); \
		if [ -n "$$pids" ]; then \
			echo "Stopping FastAPI (pids: $$pids)"; \
			kill $$pids 2>/dev/null || true; \
			sleep 1; \
		else \
			echo "FastAPI: no process found on :8000"; \
		fi'

restart-api: stop-api
	$(MAKE) api

worker:
	@bash -lc 'set -euo pipefail; \
		set -a; [ -f .env ] && source .env; set +a; \
		uv run celery -A src.workers.celery_app worker --loglevel=info'

flower:
	@bash -lc 'set -euo pipefail; \
		set -a; [ -f .env ] && source .env; set +a; \
		uv run celery -A src.workers.celery_app flower'

check-redis:
	@bash -lc 'set -euo pipefail; \
		if command -v redis-cli >/dev/null 2>&1 && redis-cli ping >/dev/null 2>&1; then \
			echo "Redis: OK"; \
			exit 0; \
		fi; \
		if command -v brew >/dev/null 2>&1 && brew list redis >/dev/null 2>&1; then \
			echo "Redis: not reachable; attempting to start via brew services..."; \
			brew services start redis || true; \
			sleep 1; \
			if command -v redis-cli >/dev/null 2>&1 && redis-cli ping >/dev/null 2>&1; then \
				echo "Redis: OK"; \
				exit 0; \
			fi; \
			echo "Redis: brew services start did not make Redis reachable."; \
			brew services list | sed -n "1p;/redis/p" || true; \
		fi; \
		echo "Redis: NOT running."; \
		echo ""; \
		echo "Install/start options:"; \
		echo "  - Homebrew: brew install redis && brew services start redis"; \
		echo "  - Foreground: redis-server"; \
		echo "  - Docker: docker run --rm -p 6379:6379 redis:7"; \
		echo ""; \
		echo "Then re-run: make up"; \
		exit 1'

check-postgres:
	@bash -lc 'set -euo pipefail; \
		if command -v pg_isready >/dev/null 2>&1; then \
			if pg_isready -h localhost -p 5432 >/dev/null 2>&1; then \
				echo "Postgres: OK"; \
				exit 0; \
			fi; \
		fi; \
		echo "Postgres: NOT reachable on localhost:5432."; \
		echo ""; \
		echo "Install/start options:"; \
		echo "  - Homebrew: brew install postgresql@16 && brew services start postgresql@16"; \
		echo "  - Docker: docker run --rm -p 5432:5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=finagentx postgres:16"; \
		echo ""; \
		echo "Also ensure DATABASE_URL is set (example):"; \
		echo "  export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finagentx"; \
		echo ""; \
		echo "Then re-run: make up"; \
		exit 1'

dev:
	@bash -lc 'set -euo pipefail; \
		set -a; [ -f .env ] && source .env; set +a; \
		(uv run uvicorn src.api.main:app --reload) & api_pid=$$!; \
		(uv run celery -A src.workers.celery_app worker --loglevel=info) & worker_pid=$$!; \
		trap "kill $$api_pid $$worker_pid 2>/dev/null || true" INT TERM EXIT; \
		wait'

dev-flower:
	@bash -lc 'set -euo pipefail; \
		set -a; [ -f .env ] && source .env; set +a; \
		(uv run uvicorn src.api.main:app --reload) & api_pid=$$!; \
		(uv run celery -A src.workers.celery_app worker --loglevel=info) & worker_pid=$$!; \
		(uv run celery -A src.workers.celery_app flower) & flower_pid=$$!; \
		trap "kill $$api_pid $$worker_pid $$flower_pid 2>/dev/null || true" INT TERM EXIT; \
		wait'

up: check-redis check-postgres dev

up-flower: check-redis check-postgres dev-flower

down:
	@bash -lc 'set -euo pipefail; \
		echo "Stopping API (port :8000)..."; \
		api_pids=$$(lsof -ti tcp:8000 2>/dev/null || true); \
		if [ -n "$$api_pids" ]; then kill $$api_pids 2>/dev/null || true; fi; \
		echo "Stopping Celery/Flower (best-effort)..."; \
		pkill -f "celery -A src.workers.celery_app worker" 2>/dev/null || true; \
		pkill -f "celery -A src.workers.celery_app flower" 2>/dev/null || true; \
		pkill -f "uvicorn src.api.main:app" 2>/dev/null || true; \
		if command -v brew >/dev/null 2>&1; then \
			echo "Stopping brew services (best-effort)..."; \
			brew services stop redis >/dev/null 2>&1 || true; \
			brew services stop postgresql@16 >/dev/null 2>&1 || true; \
		fi; \
		echo "Done."'
