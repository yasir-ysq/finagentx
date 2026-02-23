.PHONY: help install api worker flower dev dev-flower up up-flower check-redis

help:
	@echo "Targets:"
	@echo "  make install      Install dependencies via uv"
	@echo "  make api          Run FastAPI (uvicorn) with reload"
	@echo "  make worker       Run Celery worker"
	@echo "  make flower       Run Flower (Celery monitoring UI)"
	@echo "  make dev          Run API + worker (2 processes)"
	@echo "  make dev-flower   Run API + worker + flower (3 processes)"
	@echo "  make up           Run full local stack (Redis check + API + worker)"
	@echo "  make up-flower    Run full local stack (Redis check + API + worker + flower)"

install:
	uv sync

api:
	uv run uvicorn src.api.main:app --reload

worker:
	uv run celery -A src.workers.celery_app worker --loglevel=info

flower:
	uv run celery -A src.workers.celery_app flower

check-redis:
	@bash -lc 'set -euo pipefail; \
		if command -v redis-cli >/dev/null 2>&1 && redis-cli ping >/dev/null 2>&1; then \
			echo "Redis: OK"; \
			exit 0; \
		fi; \
		if command -v brew >/dev/null 2>&1; then \
			if brew list redis >/dev/null 2>&1; then \
				echo "Redis: not reachable; attempting to start via brew services..."; \
				brew services start redis >/dev/null 2>&1 || true; \
				if command -v redis-cli >/dev/null 2>&1 && redis-cli ping >/dev/null 2>&1; then \
					echo "Redis: OK"; \
					exit 0; \
				fi; \
			fi; \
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

dev:
	@bash -lc 'set -euo pipefail; \
		(uv run uvicorn src.api.main:app --reload) & api_pid=$$!; \
		(uv run celery -A src.workers.celery_app worker --loglevel=info) & worker_pid=$$!; \
		trap "kill $$api_pid $$worker_pid 2>/dev/null || true" INT TERM EXIT; \
		wait'

dev-flower:
	@bash -lc 'set -euo pipefail; \
		(uv run uvicorn src.api.main:app --reload) & api_pid=$$!; \
		(uv run celery -A src.workers.celery_app worker --loglevel=info) & worker_pid=$$!; \
		(uv run celery -A src.workers.celery_app flower) & flower_pid=$$!; \
		trap "kill $$api_pid $$worker_pid $$flower_pid 2>/dev/null || true" INT TERM EXIT; \
		wait'

up: check-redis dev

up-flower: check-redis dev-flower
