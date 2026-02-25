# Developer Guide: finagentx

Welcome to the development guide for **finagentx**. This project is a specialized AI agent framework leveraging LangChain and OpenAI. We use **uv** for lightning-fast dependency management and packaging.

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

### 3. Configure API Credentials

Create a `.env` file in the project root to manage your secrets:

```bash
cp .env.example .env  # If .env.example exists, otherwise create manually
```

Then add your API keys:

```bash
OPENAI_API_KEY=your_openai_key_here
SERPER_API_KEY=your_serper_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langchain_key_here

# Postgres (local)
# Use a username/password instead of relying on peer/trust auth.
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finagentx

# Redis (local)
REDIS_URL=redis://localhost:6379/0
```

> **Note (local vs stage/prod):** In local development, the `Makefile` targets (`make api`, `make worker`, `make up`) load environment variables by sourcing `.env` in a shell. If you use shell-style variable expansion like `${APP_DB_USER}` inside `DATABASE_URL`, it will only be expanded in that case.
>
> In stage/prod, do **not** rely on `.env` file parsing or interpolation. DevOps should set `DATABASE_URL` directly in the runtime environment (Kubernetes/ECS/systemd/etc.).

> **Important:** Never commit your `.env` file to version control. It should already be in `.gitignore`.

### 4. Verify Your Setup

Confirm everything is working correctly:

```bash
# Check Python version (should be 3.12.x)
uv run python --version

# Run the agent to verify installation
uv run python -m finagentx.main
```

If both commands run without errors, you're ready to start developing!

### 5. Importing FastAPI Endpoints into Postman (Using URL)

FastAPI automatically exposes an OpenAPI (Swagger) specification that Postman can import directly by URL.

#### Default OpenAPI URL
When running FastAPI locally, the OpenAPI schema is available at:

- http://127.0.0.1:8000/openapi.json  
- http://localhost:8000/openapi.json  

> Note: Adjust the port or base path if your application runs on a different configuration (for example, `http://localhost:8080/openapi.json`).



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
└── .env                  # Environment variables (not committed)
```

---

## 🌐 API Server (FastAPI)

The project exposes a REST API built with **FastAPI** for interacting with the agent programmatically.

### Running the API Server

Start the development server with hot-reload:

```bash
uv run uvicorn src.api.main:app --reload
```

The server will start at `http://localhost:8000`.

### Stopping the API Server

Press `Ctrl+C` in the terminal where the server is running. If running as a background process:

```bash
pkill -f uvicorn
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
curl -X POST "http://localhost:8000/api/v1/documents" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/your/file.pdf"
```

Uploaded files are stored in `data/uploads/`. The upload endpoint returns a `task_id` that can be used to track the embedding processing status.

### Example: Search Documents

```bash
curl -X POST "http://localhost:8000/api/v1/documents/search" \
  -H "Content-Type: application/json" \
  -d '{"query":"credit card payment","top_k":5}'
```

If the FAISS index has not been created yet, the endpoint returns an empty result set:

```json
{"query":"credit card payment","top_k":5,"results":[]}
```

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

- **Redis server** must be installed and running locally (default: `localhost:6379`)
  ```bash
  # macOS (Homebrew)
  brew install redis
  brew services start redis

  # Or run directly in foreground (Ctrl+C to stop)
  redis-server

  # Or run via Docker
  docker run --rm -p 6379:6379 redis:7
  ```

- Set `REDIS_URL` environment variable if using a different Redis instance:
  ```bash
  export REDIS_URL=redis://your-redis-host:6379/0
  ```

- **PostgreSQL** must be installed and running locally (default: `localhost:5432`). Follow these steps so the app user is created before the database and owns it from the start:
  1. **Install and start PostgreSQL (pick one):**
      ```bash
      # macOS (Homebrew)
      brew update
      brew install postgresql
      brew services start postgresql
      ```

      ```bash
      # Docker (ephemeral local dev)
      docker run --rm -p 5432:5432 \
        -e POSTGRES_PASSWORD=postgres \
        postgres:16
      ```

  2. **Bootstrap the database and app user (idempotent — safe to re-run):**

      The bootstrap script (`scripts/bootstrap_db.py`) connects as a PG superuser and creates:
      - The application user (`finagentx_app_user`)
      - The environment-specific database (`finagentx_developer`, `finagentx_stage`, or `finagentx_prod`)
      - Schema-level privileges so the app user can manage tables/sequences

      ```bash
      # Ensure your .env has the bootstrap variables (see .env.example),
      # then run:
      make db-bootstrap
      ```

      The script reads these env vars (all have sensible defaults for local dev):

      | Variable | Default | Description |
      |----------|---------|-------------|
      | `FINAGENTX_ENV` | `developer` | Suffix for DB name: `finagentx_<env>` (`developer`, `stage`, `prod`) |
      | `PG_SUPERUSER` | `postgres` | PG superuser to connect as |
      | `PG_SUPERUSER_PASSWORD` | *(empty)* | Superuser password (empty works with local trust auth) |
      | `PG_HOST` | `localhost` | PostgreSQL host |
      | `PG_PORT` | `5432` | PostgreSQL port |
      | `APP_DB_USER` | `finagentx_app_user` | App-level DB user to create |
      | `APP_DB_PASSWORD` | `finagentx_app_pwd` | Password for the app user |

      **Stage / Prod example** (platform team):
      ```bash
      FINAGENTX_ENV=stage \
      PG_SUPERUSER=postgres \
      PG_SUPERUSER_PASSWORD=<superuser-secret> \
      PG_HOST=my-rds-host.aws.com \
      APP_DB_PASSWORD=<strong-app-password> \
        uv run python scripts/bootstrap_db.py
      ```

      > **Note:** The bootstrap script handles infrastructure-level concerns (creating the
      > database, the application user, and granting privileges) that must happen *before*
      > Alembic can connect.  After bootstrapping, use Alembic for all schema changes.

  3. **Configure the connection string (store in `.env`):**
      ```bash
      DATABASE_URL=postgresql://finagentx_app_user:finagentx_app_pwd@localhost:5432/finagentx_developer
      ```

      > For stage/prod deployments, set `DATABASE_URL` directly in the runtime environment rather than relying on `.env` file interpolation.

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

> **Tip:** `make up` and `make up-flower` automatically run `make db-migrate` before starting the API and worker, so your local DB is always up to date.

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

Run the worker in a separate terminal:

```bash
uv run celery -A src.workers.celery_app worker --loglevel=info
```

### Local Development vs Stage/Prod (Managed)

In local development, you typically run the processes manually in separate terminals (Redis, Celery worker, and FastAPI).

In stage/prod, the Celery worker should run as a managed long-running process (it must always be running to process queued tasks). Common approaches:

- **Docker Compose**
  - Run `api`, `redis`, and a separate `worker` service running the Celery command.
- **Kubernetes**
  - Deploy a separate worker Deployment for Celery (scale independently from the API).
- **systemd / supervisor** on VMs
  - Configure a service that runs the Celery command and restarts on failure.

Regardless of environment, keep these configuration points consistent:

- `REDIS_URL` must point to the same Redis instance for API + worker.
- `DATABASE_URL` must point to the same PostgreSQL instance for API + worker.
- `OPENAI_API_KEY` must be available to the worker (embedding generation and FAISS load).

### Running the Full Stack

You need three processes running:

1. **Redis** (message broker)
2. **Celery worker** (background task processor)
3. **FastAPI server** (API)

```bash
# Terminal 1: Redis
redis-server

# Terminal 2: Celery worker
uv run celery -A src.workers.celery_app worker --loglevel=info

# Terminal 3: FastAPI
uv run uvicorn src.api.main:app --reload
```

If you prefer a single command for local development, use:

```bash
make up
```

### Monitoring with Flower

Flower provides a real-time web UI for monitoring Celery tasks and workers:

```bash
uv run celery -A src.workers.celery_app flower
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
- **Tables**:
  - `document_metadata`: Stores file info (filename, path, type, chunk count, timestamps)
  - `document_chunks`: Stores the actual text content of each chunk with `document_id` and `chunk_index`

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
| `.env` not loading | Verify `.env` is in project root and properly formatted |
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