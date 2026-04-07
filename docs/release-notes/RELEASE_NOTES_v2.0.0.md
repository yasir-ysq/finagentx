# FinAgentX v2.0.0 – Full Dockerisation

> **Date:** 2026-03-07
> **Branch merged:** `release-v2.0.0` → `main`
> **Tag:** `v2.0.0`

---

## Overview

**FinAgentX v2.0.0** fully containerises the application stack with **Docker Compose**. Every service – FastAPI API, Celery worker, PostgreSQL, Redis, and Flower – now runs inside Docker containers with a single `make up` command. Secrets are managed via Docker secrets (file-based), health checks are wired throughout, and the Makefile has been rewritten to proxy all commands through Docker Compose.

This is a **major version bump** because:

- The default development and deployment workflow has fundamentally changed from native processes to containers.
- Configuration defaults (paths, hostnames, Ollama URL) now target the Docker environment.
- The Makefile contract has changed – previous bare-metal targets (`check-redis`, `check-postgres`, `dev`, `dev-flower`, etc.) have been removed and replaced with Docker-native equivalents.

---

## What's New

### Docker Compose Stack (`docker-compose.yml`)

| Service | Image / Build | Exposed Port |
|---|---|---|
| **postgres** | `postgres:18-alpine` | `5432` |
| **redis** | `redis:8-alpine` | `6379` |
| **api** | Custom `Dockerfile` (FastAPI + uvicorn) | `8000` |
| **worker** | Custom `Dockerfile` (Celery prefork) | — |
| **flower** | Custom `Dockerfile` (Celery Flower) | `5555` (opt-in via `--profile flower`) |

- All services have **health checks** with proper `depends_on` conditions.
- Named volumes for `pgdata`, `redisdata`, `uploads`, and `faiss_index` ensure data persistence across restarts.
- Ports are configurable via env vars (`PG_PORT_PUBLISH`, `REDIS_PORT_PUBLISH`, `API_PORT_PUBLISH`, `FLOWER_PORT_PUBLISH`).

### Dockerfile & Entrypoint (`Dockerfile`, `docker/entrypoint.sh`)

- Multi-purpose image used by `api`, `worker`, and `flower` services.
- Entrypoint runs **Alembic migrations automatically** on API startup when `RUN_MIGRATIONS=true` (set only for the `api` container, so migrations execute exactly once even when scaling workers).

### Docker Secrets

- Sensitive values (`pg_password`, `openai_api_key`) are stored as plain-text files in `./secrets/` (gitignored) and mounted at `/run/secrets/` inside containers.
- `secrets.example/` directory with `README.md` provides a template for setting up secrets.
- `make init-secrets` copies `secrets.example/` → `secrets/` for first-time setup.

### `.dockerignore`

- New file prevents unnecessary context (`.git`, `data/`, `.venv`, notebooks, etc.) from being sent to the Docker build daemon.

### File-Based Secret Resolution (`src/config.py`)

- New `@model_validator` (`_resolve_file_secrets`) on `Settings` reads `APP_DB_PASSWORD_FILE` and `OPENAI_API_KEY_FILE` at startup, populating the corresponding value fields from Docker secret file paths.
- `openai_api_key` field added to `Settings`.

---

## What Changed

### Makefile – Docker-Native Workflow

The Makefile has been **rewritten** to route all commands through Docker Compose:

| Target | Description |
|---|---|
| `make build` | Build all Docker images |
| `make up` | Start full stack (postgres, redis, api, worker) |
| `make up-flower` | Start full stack including Flower UI |
| `make down` | Stop and remove containers |
| `make logs` | Tail logs from all services |
| `make ps` | Show running container status |
| `make clean` | Remove containers, volumes, and images |
| `make env` | Create `.env` from `.env.example` |
| `make init-secrets` | Create `secrets/` from `secrets.example/` |
| `make db-migrate` | Run Alembic migrations inside the API container |
| `make db-migration` | Generate a new Alembic migration |
| `make inspect-index` | Inspect FAISS index inside the container |

**Removed targets** (no longer needed with Docker): `check-redis`, `check-postgres`, `dev`, `dev-flower`, `api`, `stop-api`, `restart-api`, `worker`, `flower`, `start-jupyter`, `stop-jupyter`, `run-notebook`.

### Configuration Defaults (`src/config.py`)

- `storage_local_dir` default → `/app/data/uploads` (Docker volume mount)
- `faiss_index_dir` default → `/app/data/faiss_index` (Docker volume mount)
- `ollama_base_url` default → `http://host.docker.internal:11434` (reaches host Ollama from inside Docker)

### `.env.example`

- Updated with Docker-oriented defaults and documentation for all new env vars.

### Developer Guide (`docs/developer.md`)
- Rewritten for Docker-first workflow with updated setup instructions, troubleshooting table, and useful commands.

---

## Bug Fixes & Improvements

### FAISS Index Guard (`src/embeddings/retriever.py`)

- New `_ensure_index_exists()` helper raises a clear `FileNotFoundError` when the FAISS index directory is missing or empty, preventing cryptic errors on first query before any documents are uploaded.
- Applied to both `get_retriever()` and `retrieve_with_source()`.

### FAISS Empty-Directory Check (`src/workers/tasks.py`)

- `delete_documents_from_faiss` and `process_file_for_embedding_impl` now check `INDEX_PATH.exists() and any(INDEX_PATH.iterdir())` instead of just `INDEX_PATH.exists()`, correctly handling empty index directories (common with Docker volume mounts).

### Document Replace Simplification (`src/workers/tasks.py`)

- Removed redundant pre-existence DB check in `replace_document` – the task now proceeds directly to delete + re-index, which is idempotent and avoids a race condition.

### Search Endpoint Improvements (`src/api/routes/documents.py`)

- Refinements to the document search endpoint.

### Bootstrap Script Update (`scripts/bootstrap_db.py`, `scripts/reset_finagentx_db.py`)

- Updated to work within the Docker environment.

---

## Quick Start

```bash
# 1. Clone the repo
git clone git@github.com:yasir-ysq/finagentx.git
cd finagentx

# 2. Create environment and secrets
make env             # creates .env from .env.example
make init-secrets    # creates secrets/ from secrets.example/
# Edit secrets/pg_password.txt and secrets/oauth2_client_secret.txt

# 3. Start the full stack
make up

# 4. (Optional) Start with Flower monitoring
make up-flower
```

| Service | URL |
|---|---|
| **API** | http://localhost:8000 |
| **Swagger UI** | http://localhost:8000/docs |
| **Flower** | http://localhost:5555 (if started) |

---

## Breaking Changes

- **Makefile targets removed** – scripts and CI relying on `make dev`, `make check-redis`, `make check-postgres`, `make start-jupyter`, etc. must be updated.
- **Default paths changed** – `storage_local_dir` and `faiss_index_dir` now default to `/app/data/...` (Docker paths). If running outside Docker, override these in `.env`.
- **Ollama URL changed** – defaults to `host.docker.internal:11434`. Override `OLLAMA_BASE_URL` if running Ollama on a different host.

---

## Known Limitations

- Agent modules (`BillReminder`, `BudgetAnalyzer`, etc.) remain stubs.
- No authentication on API endpoints – intended for local/personal use.
- No CI/CD pipeline yet for automated Docker image builds.
- Jupyter notebook targets have been removed; run notebooks on the host with `uv run jupyter notebook`.

---

## What's Coming Next

- Agent orchestration (autonomous budget & bill tracking)
- Frontend / chat UI
- Multi-user support with auth
- CI/CD pipeline with automated Docker image publishing

---

## Full Changelog

See [CHANGELOG.md](../../CHANGELOG.md) for the complete list of changes.
