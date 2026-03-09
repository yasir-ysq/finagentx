# FinAgentX v1.0.0 – Local-First Safe-Point Release

> **Date:** 2026-03-01  
> **Branch merged:** `externalize-storage` → `main`  
> **Tag:** `v1.0.0`

---

## Overview

This is the first versioned release of **FinAgentX** – a private, local AI companion for personal financial insight.

This release marks a **safe-point checkpoint** before significant architectural changes begin. The entire stack runs **end-to-end on a local machine without Docker**. Postgres and Redis are run as native processes (e.g. via Homebrew on macOS), and all LLM inference can be done with either an OpenAI API key or a locally running [Ollama](https://ollama.com) instance.

---

## What's Included

### Core Infrastructure

| Component | Detail |
|---|---|
| **FastAPI** | REST API with document upload, async task status polling, and RAG infer endpoints |
| **Celery + Redis** | Async background worker that processes uploaded documents and builds the vector index |
| **PostgreSQL + Alembic** | Relational DB for document metadata with schema migrations managed by Alembic |
| **FAISS** | Local vector index for semantic search over uploaded financial documents |
| **LangChain RAG** | Retrieval-Augmented Generation pipeline (HuggingFace embeddings + OpenAI/Ollama LLM) |
| **Flower** | Optional Celery task monitoring UI |

### Storage Abstraction

The storage layer is fully pluggable. The backend is selected by setting `STORAGE_BACKEND` in `.env`:

| Value | Backend |
|---|---|
| `local` | Local filesystem (`data/uploads/`) |
| `s3` | AWS S3 |
| `gcs` | Google Cloud Storage |
| `azure` | Azure Blob Storage |

### Configurable LLM

Set `LLM_PROVIDER` in `.env` to switch between:
- `openai` – uses `gpt-4o-mini` by default (configurable via `OPENAI_MODEL`)
- `ollama` – uses a local Ollama server (configurable via `OLLAMA_MODEL` / `OLLAMA_BASE_URL`)

---

## Running Locally (No Docker Required)

### Prerequisites

- macOS or Linux
- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (`brew install uv`)
- PostgreSQL running locally (`brew install postgresql@16 && brew services start postgresql@16`)
- Redis running locally (`brew install redis && brew services start redis`)
- An OpenAI API key **or** a local [Ollama](https://ollama.com) install

### Quick Start

```bash
# 1. Clone and install
git clone git@github.com:yasir-ysq/finagentx.git
cd finagentx
uv sync

# 2. Configure environment
cp .env.example .env
# Edit .env – fill in OPENAI_API_KEY (or OLLAMA settings), DATABASE_URL, REDIS_URL

# 3. Bootstrap the database and run migrations
make db-bootstrap   # creates Postgres role + database
make db-migrate     # runs Alembic to head

# 4. Start the full stack (API + Celery worker)
make up

# 5. (Optional) Open Flower to monitor tasks
make up-flower
```

The API will be available at `http://localhost:8000`.  
Interactive docs (Swagger UI): `http://localhost:8000/docs`.

### Key Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/documents/upload` | Upload a PDF or TXT financial document |
| `GET` | `/api/tasks/{task_id}` | Poll async task status |
| `POST` | `/api/rag/infer` | Ask a question against your documents |

### Stopping the Stack

```bash
make down
```

---

## Makefile Reference

```
make install        Install / sync Python dependencies
make db-bootstrap   Create Postgres role + database (idempotent)
make db-migrate     Run Alembic migrations to head
make up             Start full local stack (Redis check → Postgres check → migrate → API + worker)
make up-flower      Same as up, plus Flower UI on :5555
make down           Stop API, worker, Flower; stop Redis/Postgres services
make inspect-index  Print FAISS index summary
make start-jupyter  Start Jupyter notebook server
```

---

## Known Limitations / Notes

- No Docker support in this release – by design for local-first development.
- Agent modules (`BillReminder`, `BudgetAnalyzer`, etc.) are present as stubs; full implementation is planned for a future release.
- No authentication on API endpoints – intended for local personal use only.
- FAISS index is rebuilt from scratch when a new document is uploaded (no incremental update yet).

---

## What's Coming Next

- Containerisation (Docker Compose for the full stack)
- Agent orchestration (autonomous budget & bill tracking)
- Frontend / chat UI
- Multi-user support with auth

---

## Full Changelog

See [CHANGELOG.md](../../CHANGELOG.md) for the complete list of changes.
