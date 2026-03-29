# Developer Guide: finagentx

Welcome to the development guide for **finagentx**. This project is a specialized AI agent framework leveraging LangChain and OpenAI. We use **uv** for lightning-fast dependency management and packaging.

📖 **New to the project?** Start with our [Developer Onboarding Guide](onboarding.md) for a complete walkthrough.

---

## 🛠 Prerequisites

Ensure you have the following installed on your system:

* **Python 3.12+** (see `.python-version` for the exact version)
* **Git**: For version control and cloning the repository.
* **uv**: The high-performance Python package manager.
    * *Installation:* `curl -LsSf https://astral.sh/uv/install.sh | sh` (or `brew install uv` on macOS).

---

## 🚀 Getting Started

### 1. Initialize the Project

Clone the repository and move into the project directory:

```bash
git clone https://github.com/your-username/finagentx.git
cd finagentx
```

> **Tip:** If you have `uv` installed, it will automatically use the Python version specified in `.python-version`.

### 2. Set Up the Environment

Create the virtual environment and install all dependencies (including LangChain and OpenAI) with a single command:

```bash
uv sync
```

> **Note:** This command automatically creates a `.venv` directory in your project root if it doesn't already exist.
> **Note:** `uv sync` installs from `uv.lock` for deterministic builds. You typically do not need to run `uv lock` manually first.
> **Tip:** If you want to ensure the lockfile is already up to date (e.g., in CI), use `uv sync --frozen`.

To activate the virtual environment manually (optional, for interactive shell use):

```bash
# macOS/Linux
source .venv/bin/activate

# Windows (Command Prompt)
.venv\Scripts\activate.bat

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

Alternatively, you can skip activation and use `uv run <command>` to execute commands within the environment.

### 3. Configure Environment & Secrets

The application runs entirely in Docker. Configuration is split into two pieces:

| What | Where | Committed? |
|------|-------|-----------|
| Non-secret settings | `.env` (loaded by Docker Compose) | No (`.env.example` is committed) |
| Passwords / API keys | `secrets/*.txt` (Docker Compose secrets) | No (`secrets.example/` is committed) |

```bash
# Create both from their templates (idempotent)
make env            # .env.example  → .env
make init-secrets   # secrets.example/ → secrets/
```

Then edit:
* `.env` — set `FINAGENTX_ENV`, etc. (Ollama runs in Docker, no OLLAMA_BASE_URL needed)
* `secrets/pg_password.txt` — Postgres app-user password
* `secrets/openai_api_key.txt` — OpenAI API key

Passwords are **never** stored in `.env`. The app and the Postgres container both
read them from files mounted at `/run/secrets/` using the `*_FILE` convention.

> **Important:** Never commit `.env` or `secrets/` to version control. Both are in `.gitignore`.

### 4. Verify Your Setup

Start the full stack and confirm everything is healthy:

```bash
make up          # builds images and starts all services
make ps          # confirm containers are running
make logs s=api  # tail API logs to check for errors
```

Open http://localhost:8000/health — you should get a `200 OK` response.

### 5. API Authentication & Postman Setup

#### Getting Access Tokens

All API endpoints (except `/health`) require OAuth2 authentication using Bearer tokens from Keycloak.

**Method 1: Using make token (Recommended for development)**
```bash
make token
```

**Method 2: Using Postman or curl**

**Default Credentials (SECURITY: Change for production)**:
- Client ID: `finagentx-api-client`
- Client Secret: `RVXDFVBTIPwOq5bNRITOCrU1osviUz0K` (stored in `secrets/oauth2_client_secret.txt`)

**Recommended: Generate new client secret**:
1. Go to `http://localhost:8080` → finagentx realm → Clients → finagentx-api-client → Credentials
2. Click "Regenerate secret" and copy the new secret
3. Update `secrets/oauth2_client_secret.txt` with the new secret
4. Restart Keycloak: `docker restart finagentx-keycloak-1`

**Token Endpoint**: `POST http://localhost:8080/realms/finagentx/protocol/openid-connect/token`

**Example with curl**:
```bash
curl -X POST "http://localhost:8080/realms/finagentx/protocol/openid-connect/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=finagentx-api-client" \
  -d "client_secret=RVXDFVBTIPwOq5bNRITOCrU1osviUz0K"
```

#### Importing FastAPI Endpoints into Postman

FastAPI automatically exposes an OpenAPI (Swagger) specification that Postman can import directly by URL.

**Important**: FastAPI runs on port 8000, Keycloak runs on port 8080. Keycloak does not provide OpenAPI documentation for its token endpoint.

**FastAPI OpenAPI URL** (for API endpoints):
- http://localhost:8000/openapi.json

**Keycloak Token Endpoint** (manual setup required):
- POST http://localhost:8080/realms/finagentx/protocol/openid-connect/token

**Postman Setup Steps**:
1. **Import FastAPI Collection**: Import from URL using `http://localhost:8000/openapi.json`
2. **Create Keycloak Token Request**: Manually create a POST request for the token endpoint (see curl example above)
3. **Set Authorization**:
   - Collection → Authorization → Type "Bearer Token"
   - Token: Use token from Keycloak endpoint or set up pre-request script
3. **Pre-request Script for Auto-Token Refresh**:
```javascript
const getToken = {
  url: 'http://localhost:8080/realms/finagentx/protocol/openid-connect/token',
  method: 'POST',
  header: 'Content-Type:application/x-www-form-urlencoded',
  body: {
    mode: 'urlencoded',
    urlencoded: [
      {key: 'grant_type', value: 'client_credentials'},
      {key: 'client_id', value: 'finagentx-api-client'},
      {key: 'client_secret', value: 'RVXDFVBTIPwOq5bNRITOCrU1osviUz0K'}
    ]
  }
};
pm.sendRequest(getToken, (err, res) => {
  if (err) {
    console.error(err);
  } else {
    pm.collectionVariables.set('access_token', res.json().access_token);
  }
});
```

> Note: Adjust the port or base path if your application runs on a different configuration.



---

## 📦 Dependency Management

All dependencies are defined in `pyproject.toml` — this is the single source of truth for packages. The `uv.lock` file is auto-generated and contains the full dependency graph with pinned versions for deterministic builds. Do not use `requirements.txt`.

### Adding Packages

Use `uv add` to install packages — this automatically updates `pyproject.toml`, regenerates `uv.lock`, and installs the package:

```bash
uv add httpx                    # Latest version (adds httpx>=x.x.x)
uv add "httpx==0.27.0"          # Exact version
uv add "httpx>=0.25,<0.28"      # Version range
uv add --dev pytest             # Dev-only dependency
```

No manual editing or additional steps required — `uv add` handles everything in one command.

### Common Tasks

| Task | Command |
|------|--------|
| Add a new library | `uv add <package-name>` |
| Add a dev dependency | `uv add --dev <package-name>` |
| Remove a package | `uv remove <package-name>` |
| Update all packages | `uv lock --upgrade` |
| Sync after pulling changes | `uv sync` |

> **Note:** Always run `uv sync` after pulling changes that modify `pyproject.toml` or `uv.lock`.

---

## 📁 Project Structure

```
finagentx/
├── alembic/              # Alembic migration environment
│   ├── versions/         # Auto-generated migration scripts
│   ├── env.py            # Migration runner (reads DATABASE_URL from env)
│   ├── script.py.mako    # Template for new migration files
│   └── README
├── connectors/           # External service connectors (separate Docker service)
│   ├── Makefile          # Connector-specific commands
│   ├── pyproject.toml    # Connector dependencies
│   ├── alembic/          # Connector database migrations
│   ├── google_connectors/ # Google Drive/Calendar connectors
│   ├── db/               # Connector database models
│   └── ...
├── docker/               # Docker configuration
│   ├── Dockerfile.api    # Main API/Worker/Flower image
│   └── Dockerfile.connector # Connector service image
├── src/
│   ├── agents/           # AI agent implementations
│   │   ├── bill_reminder.py
│   │   ├── budget_analyzer.py
│   │   ├── investment_tracker.py
│   │   └── spending_reporter.py
│   ├── api/              # FastAPI application
│   │   ├── main.py       # FastAPI app entry point
│   │   └── routes/       # API route handlers
│   │       ├── documents.py # Document CRUD endpoints
│   │       └── tasks.py  # Task status endpoint
│   ├── db/               # Database connection, models, and session
│   │   ├── database.py   # Engine, SessionLocal, Base, run_migrations()
│   │   └── models.py     # SQLAlchemy ORM models
│   ├── workers/          # Celery background workers
│   │   ├── celery_app.py # Celery app configuration
│   │   └── tasks.py      # Celery task definitions
│   ├── embeddings/       # Embedding utilities
│   ├── llm/              # LLM configurations
│   ├── memory/           # Memory/state management
│   └── utils.py          # Shared utilities
├── tests/                # Test files
├── notebooks/            # Jupyter notebooks for experimentation
├── data/                 # Data files (including uploads)
├── alembic.ini           # Alembic configuration (no secrets)
├── config.py             # Configuration settings
├── main.py               # Application entry point
├── pyproject.toml        # Project metadata and dependencies
├── docker-compose.yml    # Docker services configuration
└── .env                  # Environment variables (not committed)
```

---

## 🌐 API Server (FastAPI)

The project exposes a REST API built with **FastAPI** for interacting with the agent programmatically.

### Running the API Server

The API runs inside Docker. Start the full stack:

```bash
make up
```

The server will be available at `http://localhost:8000`.

### Stopping the Services

```bash
make down
```

### Restarting After Code Changes

```bash
make restart   # rebuilds images and restarts all services
```

### API Documentation

Once the server is running, interactive API documentation is available at:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health:** http://localhost:8000/health

### Available Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check endpoint |
| `POST` | `/api/v1/documents` | Create a document by uploading a file (PDF, TXT, CSV, XLSX, XLS) |
| `PUT` | `/api/v1/documents/{filename}` | Replace an existing indexed document by filename |
| `DELETE` | `/api/v1/documents/{filename}` | Delete a document by filename (removes from disk, FAISS, and PostgreSQL) |
| `POST` | `/api/v1/documents/search` | Search documents using FAISS (returns metadata + source from PostgreSQL) |
| `GET` | `/api/v1/tasks/{task_id}` | Check status of a background task |

### Example: Upload a File

```bash
# Get a token first (see OAuth2 section below)
TOKEN=$(make token 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -X POST "http://localhost/api/v1/documents" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/your/file.pdf"
```

Uploaded files are stored in `data/uploads/`. The upload endpoint returns a `task_id` that can be used to track the embedding processing status.

### Example: Search Documents

```bash
curl -X POST "http://localhost/api/v1/documents/search" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"credit card payment","top_k":5}'
```

If the FAISS index has not been created yet, the endpoint returns an empty result set:

```json
{"query":"credit card payment","top_k":5,"results":[]}
```

---

## 🔐 OAuth2 / Keycloak Authentication

All `/api/v1/*` endpoints require a valid **OAuth2 Bearer token**. The authentication
stack uses three components working together:

| Component | Role | Port |
|-----------|------|------|
| **Keycloak** | Identity provider – issues JWT access tokens | `8080` |
| **Traefik** | Reverse proxy – routes traffic, applies auth middleware | `80` (HTTP), `8081` (dashboard) |
| **OAuth2 Proxy** | Forward-auth – validates Bearer tokens against Keycloak | `4180` (internal) |

### Architecture

```
Client → Traefik (:80)
           │
           ├── ForwardAuth ──→ OAuth2 Proxy (:4180) ──→ Keycloak JWKS
           │                        ✓ / ✗
           └── (if ✓) ──────→ FastAPI API (:8000)
                                   │
                                   └── JWT claim validation (defense-in-depth)
```

### Getting an Access Token

The `finagentx-api` client is configured for the **client-credentials grant** (machine-to-machine):

```bash
# Using the Makefile helper:
make token

# Or manually via curl:
curl -s -X POST "http://localhost:8080/realms/finagentx/protocol/openid-connect/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=finagentx-api" \
  -d "client_secret=change-me-in-production"
```

The response contains an `access_token` (JWT) that you include in API requests:

```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIs...",
  "expires_in": 300,
  "token_type": "Bearer"
}
```

### Calling Protected Endpoints

Pass the token in the `Authorization` header:

```bash
TOKEN="eyJhbGciOiJSUzI1NiIs..."

# Via Traefik (recommended – full auth chain):
curl -H "Authorization: Bearer $TOKEN" http://localhost/api/v1/documents/search \
  -H "Content-Type: application/json" \
  -d '{"query":"expenses","top_k":5}'

# Direct to API (bypasses Traefik, FastAPI still validates JWT claims):
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/documents/search \
  -H "Content-Type: application/json" \
  -d '{"query":"expenses","top_k":5}'
```

### Keycloak Admin Console

Access the Keycloak admin UI at http://localhost:8080 with the credentials from `.env`:

- **Username:** `admin` (default `KC_ADMIN_USER`)
- **Password:** `admin` (default `KC_ADMIN_PASSWORD`)

From here you can manage realms, clients, roles, and users.

### Disabling Auth for Local Development

Set `OAUTH2_ENABLED=false` in `.env` to disable JWT validation inside FastAPI.
Note that if you also want to bypass Traefik, access the API directly on port 8000.

### Configuration Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `OAUTH2_ENABLED` | `true` | Enable/disable JWT validation in FastAPI |
| `KEYCLOAK_URL` | `http://keycloak:8080` | Internal Keycloak URL |
| `KEYCLOAK_REALM` | `finagentx` | Keycloak realm name |
| `KC_ADMIN_USER` | `admin` | Keycloak admin username |
| `KC_ADMIN_PASSWORD` | `admin` | Keycloak admin password |
| `OAUTH2_CLIENT_ID` | `finagentx-api` | OAuth2 client ID |
| `OAUTH2_CLIENT_SECRET` | `change-me-in-production` | OAuth2 client secret |
| `OAUTH2_COOKIE_SECRET` | *(base64 string)* | Cookie secret for OAuth2 Proxy |
| `KC_PORT_PUBLISH` | `8080` | Published Keycloak port |
| `TRAEFIK_HTTP_PORT` | `80` | Published Traefik HTTP port |
| `TRAEFIK_DASH_PORT` | `8081` | Published Traefik dashboard port |

---

## 🔄 Background Workers (Celery)

The project uses **Celery** with **Redis** as a message broker for asynchronous processing. The API enqueues work and a Celery worker consumes and executes tasks.

### End-to-End Async Flow (Upload + Delete)

The flow is the same pattern for both upload and delete:

1. FastAPI endpoint receives a request
2. The endpoint calls `some_task.delay(...)`
3. The FastAPI process (Celery client / producer / publisher) publishes a task message to Redis (broker)
4. A running Celery worker (consumer / worker) consumes the message and executes the task
5. Task result/status is stored in Redis (result backend) and can be checked via `/api/v1/tasks/{task_id}`

Tasks currently in use:

- `process_file_for_embedding(file_path, filename)`
  - Extract text
  - Chunk
  - Persist metadata/chunks to PostgreSQL
  - Add vectors to FAISS (with `document_id`/`chunk_index` metadata)
- `delete_by_filename(filename)`
  - Remove from PostgreSQL
  - Remove matching vectors from FAISS
  - Remove the uploaded file from `data/uploads/`
- `replace_document(file_path, filename)`
  - Replace-only semantics (fails if the filename is not already indexed)
  - Delete existing PostgreSQL + FAISS entries for the filename
  - Re-process the file and insert updated PostgreSQL + FAISS entries

### Prerequisites

All infrastructure runs in Docker — no local installation of Redis or PostgreSQL is required.

```bash
make up   # starts Postgres, Redis, API, and Worker
```

- **Redis** and **PostgreSQL** are defined as services in `docker-compose.yml` and start automatically.
- Secrets (passwords, API keys) are mounted from `secrets/` via Docker Compose secrets.
- The API container's entrypoint runs Alembic migrations before starting.

> **First-time setup:** Run `make db-bootstrap` once (after `make up`) to create the application database user and database. See the **Database Bootstrap** section below.

### Database Migrations (Alembic)

All database schema changes are managed by **Alembic**.  Tables are **never** created via `Base.metadata.create_all()` — migrations are the single source of truth for schema evolution across developer, stage, and prod environments.

#### How It Works

- `alembic/env.py` reads `DATABASE_URL` from the environment (same variable used by the application), so **no secrets are stored in `alembic.ini`**.
- `alembic/versions/` contains ordered migration scripts.  Each script has an `upgrade()` and `downgrade()` function.
- Alembic tracks which migrations have been applied in an `alembic_version` table in the database.

#### Database Tables (Fresh Install)

When you run migrations on a brand-new database, the following tables are created:

| Table | Description |
|-------|-------------|
| `alembic_version` | Alembic internal tracking table (stores current migration revision) |
| `document_metadata` | Stores per-document metadata: filename, path, type, chunk count, status, timestamps |
| `document_chunks` | Stores individual text chunks extracted from documents (FK → `document_metadata`) |

#### Quick Reference (Makefile)

| Command | Description |
|---------|-------------|
| `make db-migrate` | Apply all pending migrations (`alembic upgrade head`) |
| `make db-migration m="add_users_table"` | Autogenerate a new migration from model changes |
| `make db-downgrade` | Roll back the last migration (`alembic downgrade -1`) |
| `make db-downgrade rev=<revision>` | Roll back to a specific revision |
| `make db-history` | Show full migration history |
| `make db-current` | Show the revision currently applied in the database |
| `make db-check` | Verify models are in sync with the DB (no pending changes) |
| `make db-stamp` | Stamp the DB at head without running migrations |

> **Tip:** The API container's entrypoint automatically runs `alembic upgrade head` on startup, so your database is always up to date. The `make db-*` targets use one-off containers for ad-hoc database operations.

#### Typical Developer Workflow

1. **Modify a model** in `src/db/models.py` (add/change/remove a column, table, index, etc.).
2. **Generate a migration:**
   ```bash
   make db-migration m="describe_your_change"
   ```
3. **Review** the generated file in `alembic/versions/` — autogenerate is good but not perfect; verify the `upgrade()` and `downgrade()` functions.
4. **Apply the migration:**
   ```bash
   make db-migrate
   ```
5. **Commit** the migration file alongside your model changes.

#### Stage / Prod Deployments

In managed environments, run migrations as part of your deployment pipeline **before** starting the application:

```bash
# Set DATABASE_URL in the runtime environment, then:
alembic upgrade head
```

Or use the programmatic helper (useful in Docker ENTRYPOINT scripts):

```python
from src.db.database import run_migrations
run_migrations()
```

> **Important:** Never run `alembic downgrade` in production without careful planning. Downgrades can cause data loss.

#### Existing Databases (One-Time Adoption)

If your database already has tables created by the old `init_db()` method, stamp it so Alembic knows the initial migration is already applied:

```bash
make db-stamp
```

This writes the current head revision into the `alembic_version` table without executing any SQL against your existing tables.

### Starting the Celery Worker

The Celery worker runs as a separate Docker service (`worker`) and starts automatically with `make up`.

### Running the Full Stack

A single command brings up Postgres, Redis, the API, and the Celery worker:

```bash
make up
```

To include Flower (Celery monitoring UI):

```bash
make up-flower
```

To include the Connector service:

```bash
make up-connector
```

Or start everything at once:

```bash
make up && make up-flower && make up-connector
```

### Monitoring with Flower

Flower provides a real-time web UI for monitoring Celery tasks and workers.
Start the stack with the `flower` profile:

```bash
make up-flower
```

Open http://localhost:5555 to view:
- Active/completed/failed tasks
- Worker status and statistics
- Task execution times and history
- Real-time task progress

### Celery Task Features

- **Automatic retries**: Tasks retry up to 3 times with 60s delay on failure
- **Task tracking**: Use `/api/v1/tasks/{task_id}` to check task status
- **Result backend**: Task results are stored in Redis
- **Monitoring**: Use Flower web UI at http://localhost:5555

### Example: Upload and Track Processing

```bash
# Upload a file
curl -X POST "http://localhost:8000/api/v1/documents" \
  -F "file=@document.pdf"
# Response: {"filename": "document.pdf", "task_id": "abc123-...", ...}

# Check task status
curl "http://localhost:8000/api/v1/tasks/abc123-..."
# Response: {"task_id": "abc123-...", "status": "SUCCESS", "result": {...}}
```

### Task Statuses

| Status | Description |
|--------|-------------|
| `PENDING` | Task is waiting to be processed |
| `STARTED` | Task has started processing |
| `SUCCESS` | Task completed successfully |
| `FAILURE` | Task failed (check `error` field) |
| `RETRY` | Task is being retried |

---

## � Data Storage Architecture

The project uses a **dual storage approach** for RAG (Retrieval-Augmented Generation):

### FAISS Vector Database
- **Purpose**: Stores document embeddings for fast semantic similarity search
- **Location**: `src/embeddings/faiss_index/`
- **Use case**: When a user queries the system, FAISS performs vector similarity search to find relevant document chunks

### PostgreSQL Relational Database
- **Purpose**: Stores document metadata and plain text content
- **Connecting to Postgres running in Docker**:
    ```bash
      docker exec -it finagentx-postgres-1 psql -U finagentx_app_user -d finagentx_developer
    ```

### Linking FAISS and PostgreSQL
Each chunk stored in FAISS includes `document_id` and `chunk_index` in its metadata. This allows retrieval functions to:
1. Query FAISS for semantically similar vectors
2. Extract `document_id` and `chunk_index` from the returned metadata
3. Fetch the corresponding plain text from PostgreSQL's `document_chunks` table

This enables **side-by-side display** of vector search results alongside the original plain text content.

### Retrieval Example

```python
from src.embeddings.retriever import retrieve_with_source

results = retrieve_with_source("What were my expenses?", k=5)
for r in results:
    print(f"Score: {r['score']}")
    print(f"Vector content: {r['vector_content']}")
    print(f"DB content: {r['db_content']}")
    print(f"Metadata: {r['metadata']}")
```

---

## �💻 Development Workflow

### Running the Agent

Always use `uv run` to ensure you are executing within the project's isolated environment:

```bash
uv run python -m finagentx.main
```

### Code Quality

We use Ruff for linting and formatting due to its speed compatibility with uv:

```bash
uv run ruff check .
uv run ruff format .
```

### Testing

Run the test suite using pytest:

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run a specific test file
uv run pytest tests/test_agents.py

# Run tests with coverage
uv run pytest --cov=src
```

---

## 🏗 Packaging & Distribution

To build the project for distribution (generating wheels and sdist):

```bash
uv build
```

The output will be stored in the `dist/` directory.

---

## � Git Workflow

### Branch Naming Convention

* `feature/<description>` — New features
* `fix/<description>` — Bug fixes
* `docs/<description>` — Documentation updates
* `refactor/<description>` — Code refactoring

### Before Committing

```bash
# Format and lint your code
uv run ruff format .
uv run ruff check . --fix

# Run tests
uv run pytest
```

---

## 💡 Troubleshooting

| Problem | Solution |
|---------|----------|
| Dependencies out of sync | `rm -rf .venv && uv sync` |
| Import errors after pulling | `uv sync` |
| Wrong Python version | Ensure Python 3.12+ is installed, then `uv sync` |
| `.env` not loading | Verify `.env` is in project root; run `make env` to create from template |
| Containers won't start | `make logs` to check errors; `make clean` then `make up` to rebuild |
| DB connection refused | `make ps` to confirm postgres is healthy; check `secrets/pg_password.txt` |
| Permission denied (macOS/Linux) | `chmod +x .venv/bin/activate` |

### Useful Commands

* **View dependency tree:** `uv tree`
* **Check installed packages:** `uv pip list`
* **Verify Python path:** `uv run which python`

---

## 📚 Additional Resources

* [uv Documentation](https://docs.astral.sh/uv/)
* [LangChain Documentation](https://python.langchain.com/docs/)
* [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
* [Ruff Documentation](https://docs.astral.sh/ruff/)
