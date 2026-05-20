# Changelog

All notable changes to **FinAgentX** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [4.0.0] – 2026-05-20

> **Connectors & External Integrations release.**
> Introduces the Connectors package — a standalone service for syncing data from
> external platforms (Google Drive, Google Calendar) into FinAgentX's RAG pipeline.
> Also adds AI coding assistant tooling and comprehensive project documentation.

### Added

#### Connectors Package (`connectors/`)
- New standalone Python package with its own `pyproject.toml`, virtual environment, and Alembic migrations.
- `BaseConnector` abstract class with `sync()` contract and `index_content()` helper to push documents to the API.
- `ConnectorState` for persisting sync tokens across runs.
- `SyncManifest` for content deduplication via SHA-256 hashes.
- `OAuthToken` model for storing per-user OAuth credentials.
- Click-based CLI (`connectors/cli.py`) with Rich logging and `--debug` flag.
- Connector-specific Dockerfile (`docker/Dockerfile.connector`) and `--profile connector` in Docker Compose.
- Separate Alembic migration environment (`connectors/alembic/`) targeting the `connectors` schema.
- `connectors/Makefile` wrapping Docker Compose commands for the connector service.

#### Google Drive Connector (`connectors/google_drive/`)
- Full Google Drive sync: list, download, and index files into the RAG pipeline.
- Supports both Service Account and OAuth (user-based) authentication.
- Incremental sync via change tokens stored in `ConnectorState`.

#### Google Calendar Connector (`connectors/google_calendar/`)
- Fetches calendar events and indexes them for RAG queries.
- Supports both Service Account and OAuth authentication modes.
- Configurable time window for event retrieval.

#### Google OAuth Setup (`connectors/scripts/google_oauth_setup.py`)
- Interactive script to configure Google OAuth credentials and obtain refresh tokens.

#### AI Coding Assistant Integration
- `AGENTS.md` — unified project rules file symlinked to `.github/copilot-instructions.md` and `.windsurfrules`.
- Agent Skills (`.agents/skills/`) following the open Agent Skills standard: `db-migration`, `new-api-endpoint`, `new-connector`, `release`.
- GitHub Copilot prompts (`.github/copilot/prompts/`).
- Comprehensive guides: `docs/ai-coding-assistants.md`, `docs/copilot-guide.md`, `docs/windsurf-guide.md`, `docs/claude-code-guide.md`.

#### Documentation
- `docs/system-architecture.md` — full system architecture overview.
- `docs/deployment-architecture.md` — Docker service topology and networking.
- `docs/data-architecture.md` — data flow from ingestion through RAG.
- `docs/onboarding.md` — developer onboarding guide.
- `docs/release-process.md` — Release Branch methodology.
- `connectors/connector-architecture.md` — connector design patterns.
- `connectors/connector-template.md` — template for adding new connectors.

#### Scripts & Tooling
- `scripts/bump_version.py` — bumps version in both `pyproject.toml` files.
- `scripts/check_version_sync.py` — pre-commit hook to ensure version parity.
- `pre-commit-config.yaml` with version-sync check.

### Changed
- Docker Compose now includes `connector` service behind `--profile connector`.
- Environment variables consolidated: single `.env` / `.env.example` for both root and connectors.
- Ollama configuration updated for Docker networking (`host.docker.internal`).

### Fixed
- OAuth token refresh handling in FastAPI auth module.
- Various documentation corrections and link fixes.

---

## [3.0.0] – 2026-03-07

> **OAuth2 / Keycloak release.**
> All API endpoints are now secured with OAuth2 Bearer tokens.  Keycloak provides
> identity / token issuance, Traefik acts as the reverse proxy, and OAuth2 Proxy
> validates tokens via forward-auth middleware.  FastAPI also validates JWT claims
> as defense-in-depth.

### Added

#### Keycloak Identity Provider (`keycloak/`, `docker-compose.yml`)
- Keycloak 26.0 service with auto-imported realm (`finagentx-realm.json`).
- Pre-configured `finagentx-api` client for client-credentials (M2M) grant.
- `api-access` realm role mapped to the service account.

#### Traefik Reverse Proxy (`traefik/`, `docker-compose.yml`)
- Traefik v3.2 as the public entrypoint on port 80.
- Docker provider discovers services via labels.
- Dashboard exposed on port 8081 (dev only).

#### OAuth2 Proxy (`docker-compose.yml`)
- `oauth2-proxy` v7.7.1 configured as a Keycloak OIDC forward-auth validator.
- `--skip-jwt-bearer-tokens` for M2M / API-only token validation.
- `--extra-jwt-issuers` accepts tokens issued by both internal and external Keycloak URLs.

#### ForwardAuth Middleware (Traefik labels on `api` service)
- `oauth-forward-auth` middleware delegates token validation to OAuth2 Proxy.
- `/health` endpoint excluded from auth via a higher-priority Traefik router.

#### FastAPI JWT Validation (`src/api/auth.py`)
- `require_oauth2_token` dependency validates Bearer JWT claims (iss, exp) inside FastAPI.
- JWKS endpoint fetched from Keycloak for future cryptographic verification.
- Bypass mode when `OAUTH2_ENABLED=false` (local dev without Keycloak).

#### Configuration (`src/config.py`, `.env.example`)
- New settings: `KEYCLOAK_URL`, `KEYCLOAK_REALM`, `OAUTH2_ENABLED`.
- New env vars: `KC_ADMIN_USER`, `KC_ADMIN_PASSWORD`, `OAUTH2_CLIENT_ID`, `OAUTH2_CLIENT_SECRET`, `OAUTH2_COOKIE_SECRET`.

#### Makefile
- `make token` — fetch an access token from Keycloak using the client-credentials grant.

### Changed
- All `/api/v1/*` routes now require a valid OAuth2 Bearer token.
- API service in `docker-compose.yml` now depends on Keycloak and carries Traefik labels.
- `httpx` added to `pyproject.toml` dependencies.
- FastAPI app version bumped to 2.0.0.

---

## [2.0.0] – 2026-03-07

> **Full Dockerisation release.**
> The entire stack (FastAPI, Celery worker, PostgreSQL, Redis, Flower) now runs in Docker
> containers via Docker Compose. Secrets are file-based (Docker secrets), health checks are
> wired throughout, and the Makefile has been rewritten for a Docker-native workflow.

### Added

#### Docker Compose Stack (`docker-compose.yml`)
- Five-service stack: `postgres` (18-alpine), `redis` (8-alpine), `api`, `worker`, `flower`.
- Health checks on every service with `depends_on` conditions.
- Named volumes (`pgdata`, `redisdata`, `uploads`, `faiss_index`) for data persistence.
- Configurable published ports via env vars (`PG_PORT_PUBLISH`, `API_PORT_PUBLISH`, etc.).

#### Dockerfile & Entrypoint (`Dockerfile`, `docker/entrypoint.sh`)
- Multi-purpose image shared by `api`, `worker`, and `flower` services.
- Entrypoint runs Alembic migrations on API startup when `RUN_MIGRATIONS=true`.

#### Docker Secrets (`secrets.example/`)
- File-based secrets for `pg_password`, mounted at `/run/secrets/`.
- `secrets.example/` directory with README for first-time setup.
- `make init-secrets` target to bootstrap the secrets directory.

#### `.dockerignore`
- Excludes `.git`, `data/`, `.venv`, notebooks, etc. from Docker build context.

#### File-Based Secret Resolution (`src/config.py`)
- `@model_validator` (`_resolve_file_secrets`) reads `APP_DB_PASSWORD_FILE` from Docker secret paths.

#### FAISS Index Guard (`src/embeddings/retriever.py`)
- `_ensure_index_exists()` raises `FileNotFoundError` when the index directory is missing or empty.

### Changed

#### Makefile – Docker-Native Workflow
- All targets now proxy through Docker Compose (`make build`, `make up`, `make down`, `make logs`, `make ps`, `make clean`, `make env`, `make init-secrets`).
- Removed bare-metal targets: `check-redis`, `check-postgres`, `dev`, `dev-flower`, `api`, `stop-api`, `restart-api`, `worker`, `flower`, `start-jupyter`, `stop-jupyter`, `run-notebook`.

#### Configuration Defaults (`src/config.py`)
- `storage_local_dir` → `/app/data/uploads`.
- `faiss_index_dir` → `/app/data/faiss_index`.
- `ollama_base_url` → `http://host.docker.internal:11434`.

#### `.env.example` & `docs/developer.md`
- Rewritten for Docker-first workflow with updated setup, troubleshooting, and commands.

### Fixed
- FAISS empty-directory checks in `tasks.py` (`delete_documents_from_faiss`, `process_file_for_embedding_impl`) now use `INDEX_PATH.exists() and any(INDEX_PATH.iterdir())`.
- Removed redundant pre-existence DB check in `replace_document` (race-condition fix).
- Document search endpoint refinements in `documents.py`.
- Bootstrap and reset scripts updated for Docker compatibility.

---

## [1.0.0] – 2026-03-01

> **Safe-point release.**
> Full local stack running end-to-end **without Docker**. Runs on macOS/Linux with Postgres and Redis
> installed natively (e.g. via Homebrew). This release marks the completion of the core
> infrastructure before larger architectural changes begin.

### Added

#### Storage Abstraction Layer (`src/storage/`)
- `StorageBackend` abstract base class with a unified interface (`upload`, `download`, `delete`, `list`).
- **Local** backend – reads/writes files to `data/uploads/` on disk.
- **AWS S3** backend – uses `boto3` for object storage.
- **Google Cloud Storage** backend – uses `google-cloud-storage`.
- **Azure Blob Storage** backend – uses `azure-storage-blob`.
- Backend is selected at runtime via the `STORAGE_BACKEND` environment variable (`local`, `s3`, `gcs`, `azure`).
- Storage and FAISS index root paths are configurable via `DATA_DIR` / `INDEX_DIR` env vars, decoupling them from the repository.

#### RAG Pipeline & Embeddings (`src/embeddings/`)
- `IndexBuilder` – builds a FAISS flat-IP index from uploaded PDF/TXT documents using HuggingFace `sentence-transformers`.
- `RAGPipeline` – wraps the FAISS retriever + LLM chain (supports OpenAI and Ollama backends).
- `DocumentRetriever` – standalone FAISS retriever used by the infer endpoint.
- Public helpers (`build_index`, `query_rag`, `get_retriever`) exported from `src/embeddings/__init__.py`.

#### Infer / RAG API Endpoint (`src/api/routes/rag.py`)
- `POST /api/rag/infer` – accepts a natural-language question and returns an AI-generated answer grounded in the uploaded documents.

#### Configurable LLM (`src/config.py`)
- `LLM_PROVIDER` env var switches between `openai` (GPT-4o-mini default) and `ollama` (local models via Ollama).
- `OPENAI_MODEL`, `OLLAMA_MODEL`, `OLLAMA_BASE_URL` are all configurable.

#### Alembic Database Migrations (`alembic/`)
- Initial schema migration (`393135a41f13`) creating the `documents` table.
- `make db-bootstrap` – idempotent script to create the Postgres role and database.
- `make db-migrate` – runs `alembic upgrade head`.
- `make db-migration m="description"` – auto-generates a new migration.
- `make db-downgrade`, `make db-history`, `make db-current`, `make db-check`, `make db-stamp`.

#### Celery Async Worker (`src/workers/`)
- `celery_app.py` – Celery app wired to Redis broker/backend.
- `tasks.py` – `process_document` task: stores uploaded file, builds FAISS index, persists metadata to Postgres.
- `make worker` / `make flower` targets.

#### Makefile Improvements
- `make up` – full local stack: checks Redis + Postgres, runs migrations, starts API + worker.
- `make up-flower` – same as above plus Flower UI.
- `make down` – gracefully stops API, worker, Flower; attempts to stop Redis and Postgres via Homebrew.
- `make inspect-index` – prints FAISS index summary (vector count, filenames, chunk previews).
- `make start-jupyter` / `make stop-jupyter` / `make run-notebook`.

#### Scripts (`scripts/`)
- `bootstrap_db.py` – creates Postgres role + database idempotently.
- `reset_finagentx_db.py` – drops and recreates the database (useful during development).
- `inspect_index.py` – CLI tool to inspect the FAISS index contents.

#### Structured Logging (`src/logging_config.py`)
- Centralised `setup_logging()` call with configurable log level via `LOG_LEVEL` env var.
- JSON-friendly formatter ready for future log aggregation.

#### Jupyter Notebook (`notebooks/explore_index.ipynb`)
- Interactive notebook for exploring, visualising, and querying the FAISS index.

#### Agent Stubs (`src/agents/`)
- Placeholder modules for `BillReminder`, `BudgetAnalyzer`, `InvestmentTracker`, `SpendingReporter` – ready to be wired up in a future release.

### Changed
- `src/api/routes/documents.py` – upload route now dispatches `process_document` Celery task instead of building the index inline.
- `src/api/routes/tasks.py` – task status polling endpoint updated to match new Celery result schema.
- `docs/developer.md` – expanded significantly with local setup, Makefile reference, storage configuration, and run-book.

### Fixed
- FAISS index and uploaded files are no longer stored inside the repository root; paths are now resolved from env vars.
- Removed accidentally committed sample upload files from `data/uploads/`.

---

## [Unreleased]

> Changes that are in-progress or planned but not yet released.

---

[4.0.0]: https://github.com/yasir-ysq/finagentx/releases/tag/v4.0.0
[3.0.0]: https://github.com/yasir-ysq/finagentx/releases/tag/v3.0.0
[2.0.0]: https://github.com/yasir-ysq/finagentx/releases/tag/v2.0.0
[1.0.0]: https://github.com/yasir-ysq/finagentx/releases/tag/v1.0.0
[Unreleased]: https://github.com/yasir-ysq/finagentx/compare/v4.0.0...HEAD
