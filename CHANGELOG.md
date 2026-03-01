# Changelog

All notable changes to **FinAgentX** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.1.0] – 2026-03-01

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
- `developer.md` – expanded significantly with local setup, Makefile reference, storage configuration, and run-book.

### Fixed
- FAISS index and uploaded files are no longer stored inside the repository root; paths are now resolved from env vars.
- Removed accidentally committed sample upload files from `data/uploads/`.

---

## [Unreleased]

> Changes that are in-progress or planned but not yet released.

---

[0.1.0]: https://github.com/yasir-ysq/finagentx/releases/tag/v0.1.0
[Unreleased]: https://github.com/yasir-ysq/finagentx/compare/v0.1.0...HEAD
