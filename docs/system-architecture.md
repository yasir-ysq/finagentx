# FinAgentX - System Architecture

> **Last Updated**: May 2026

## Overview

FinAgentX is a **financial AI agent platform**. It ingests documents, builds a FAISS vector index, and exposes RAG-powered agents for personal finance tasks (bills, budgets, investments). External data flows in via connectors (Google Drive, Google Calendar).

---

## High-Level Flow

```mermaid
flowchart TB
    subgraph INGESTION["Ingestion"]
        direction LR
        UPLOAD["File Upload<br/><i>PDF, CSV, TXT, MD</i>"]
        GDRIVE["Google Drive<br/>Connector"]
        GCAL["Google Calendar<br/>Connector"]
    end

    subgraph PROCESSING["Async Processing (Celery)"]
        direction TB
        EXTRACT["Text Extraction<br/><i>PDF, CSV, Excel, plaintext</i>"]
        CHUNK["Chunking<br/><i>RecursiveCharacterTextSplitter</i>"]
        EMBED["Embedding<br/><i>HuggingFace / OpenAI</i>"]
        EXTRACT --> CHUNK --> EMBED
    end

    subgraph STORAGE["Storage"]
        direction LR
        POSTGRES["PostgreSQL<br/><i>document_metadata<br/>document_chunks</i>"]
        FAISS["FAISS Index<br/><i>vector search</i>"]
    end

    subgraph AGENTS["Agents (RAG)"]
        direction LR
        BILL["Bill Reminder"]
        BUDGET["Budget Analyzer"]
        INVEST["Investment Tracker"]
        SPEND["Spending Reporter"]
    end

    subgraph API["FastAPI + OAuth2"]
        direction LR
        ENDPOINTS["/api/v1/documents<br/>/api/v1/rag<br/>/api/v1/tasks<br/>/health"]
    end

    INGESTION --> PROCESSING
    PROCESSING --> STORAGE
    STORAGE --> AGENTS
    AGENTS --> API
```

---

## Docker Services

All services are defined in the root `docker-compose.yml`.

| Service | Image / Dockerfile | Purpose |
|---|---|---|
| **postgres** | `postgres:18-alpine` | Metadata & connector state |
| **redis** | `redis:8-alpine` | Celery broker + result backend |
| **ollama** | `ollama/ollama:latest` | Default LLM server (llama3) |
| **keycloak** | `keycloak:26.0.0` | Identity provider (OIDC) |
| **traefik** | `traefik:v3.2` | Reverse proxy with forward-auth |
| **oauth2-proxy** | `oauth2-proxy:v7.7.1` | Bearer token validation at edge |
| **api** | `docker/Dockerfile.api` | FastAPI application (uvicorn) |
| **worker** | `docker/Dockerfile.api` | Celery worker (prefork pool) |
| **flower** | `docker/Dockerfile.api` | Celery monitoring UI (profile: `flower`) |
| **connector** | `docker/Dockerfile.connector` | External integrations (profile: `connector`) |

---

## API Layer

Routes are in `src/api/routes/`. All `/api/v1/*` routes require OAuth2 via `require_oauth2_token`.

| Prefix | Module | Description |
|---|---|---|
| `/api/v1/documents` | `documents.py` | Upload, list, delete, replace documents |
| `/api/v1/rag` | `rag.py` | Query the RAG pipeline |
| `/api/v1/tasks` | `tasks.py` | Check Celery task status |
| `/health` | `main.py` | Health check (no auth) |

---

## Document Processing Pipeline

1. **Upload** — file saved to storage backend (local / S3 / GCS / Azure)
2. **Celery task** (`process_file_for_embedding`) — extracts text from PDF, CSV, Excel, or plaintext
3. **Chunking** — `RecursiveCharacterTextSplitter` (1000 chars, 100 overlap)
4. **Persist** — chunks saved to `finagentx.document_chunks`; metadata to `finagentx.document_metadata`
5. **Index** — embeddings generated (HuggingFace `all-MiniLM-L6-v2` default) and added to FAISS index

Delete and replace operations also run as Celery tasks.

---

## Data Model

### API schema (`finagentx`)

| Table | Key columns |
|---|---|
| `document_metadata` | `id`, `filename`, `file_path`, `file_type`, `chunk_count`, `status`, `celery_task_id`, `last_error` |
| `document_chunks` | `id`, `document_id` (FK), `chunk_index`, `content` |

### Connectors schema (`connectors`)

| Table | Key columns |
|---|---|
| `connector_state` | `connector_name`, `key`, `value` |
| `sync_manifest` | `content_id`, `content_hash` (SHA-256), `metadata_json` |
| `oauth_tokens` | `provider`, `user_email`, `access_token`, `refresh_token`, `client_id`, `client_secret` |

Migrations are managed by Alembic — `alembic/` for the API, `connectors/alembic/` for connectors.

---

## Connectors

Connectors are a **separate package** in `connectors/` with their own `pyproject.toml`, Alembic config, and Docker service.

All connectors extend `BaseConnector` (`connectors/base.py`) and implement `sync()`. They use `ConnectorState` for sync tokens, `SyncManifest` for SHA-256 deduplication, and `index_content()` to push documents to the API's `/api/v1/documents/` endpoint.

| Connector | Module | Data synced |
|---|---|---|
| **Google Drive** | `connectors/google_drive/drive.py` | Docs, Sheets (exported), text files |
| **Google Calendar** | `connectors/google_calendar/calendar.py` | Calendar events (formatted as text) |

---

## Agents

Agents live in `src/agents/` and are thin wrappers around the RAG pipeline (`run_rag()`). They send a domain-specific prompt and return the LLM response.

| Agent | Class | Purpose |
|---|---|---|
| **Bill Reminder** | `BillReminder` | List upcoming bills and due dates |
| **Budget Analyzer** | `BudgetAnalyzer` | Analyze spending patterns |
| **Investment Tracker** | `InvestmentTracker` | Summarize portfolio data |
| **Spending Reporter** | `SpendingReporter` | Generate monthly spending reports |

---

## RAG Pipeline

- **Embeddings**: HuggingFace (`all-MiniLM-L6-v2`) or OpenAI — configured via `EMBEDDING_PROVIDER`
- **Vector store**: FAISS (on-disk at `FAISS_INDEX_DIR`)
- **LLM**: Ollama (`llama3`) by default; also supports OpenAI and HuggingFace — configured via `LLM_PROVIDER`
- **Chain**: LangChain `RetrievalQA` in `src/embeddings/rag_pipeline.py`

---

## Authentication

### Keycloak OAuth 2.0 (Machine-to-Machine)
- **Grant**: Client Credentials
- **Purpose**: Secures `/api/v1/*` endpoints
- **Stack**: Keycloak 26.0 + Traefik forward-auth + OAuth2 Proxy (defense-in-depth)
- **Implementation**: `src/api/auth.py` — `require_oauth2_token` dependency

### Google OAuth 2.0 (User Consent)
- **Grant**: Authorization Code Flow
- **Purpose**: Access user's Google Drive / Calendar data
- **Tokens**: Stored in `connectors.oauth_tokens` table per `user_email`
- **Implementation**: `connectors/google_drive/drive.py`, `connectors/google_calendar/calendar.py`

---

## Technology Stack

| Component | Technology |
|---|---|
| **API framework** | FastAPI (uvicorn) |
| **Task queue** | Celery + Redis 8 |
| **Database** | PostgreSQL 18 |
| **Vector store** | FAISS |
| **Embeddings** | HuggingFace `all-MiniLM-L6-v2` (default) / OpenAI |
| **LLM** | Ollama `llama3` (default) / OpenAI / HuggingFace |
| **Auth** | Keycloak 26.0 + OAuth2 Proxy + Traefik v3.2 |
| **File storage** | Local, S3, GCS, or Azure Blob |
| **PDF parsing** | PyPDF2 |
| **Orchestration** | Docker Compose |
| **Connectors** | Google Drive, Google Calendar |
