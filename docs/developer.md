# Developer Guide: finagentx

Welcome to the development guide for **finagentx**. This project is a specialized AI agent framework leveraging LangChain and OpenAI. All development happens inside Docker containers.

📖 **New to the project?** Start with our [Developer Onboarding Guide](onboarding.md) for a complete walkthrough.

---

## 🛠 Prerequisites

Ensure you have the following installed on your system:

* **Docker & Docker Compose**: Required for running all services
* **Git**: For version control and cloning the repository

---

## 🚀 Getting Started

**Before using this guide**: Ensure FinAgentX is running locally by following the [Developer Onboarding Guide](onboarding.md).

The onboarding guide covers:
- Prerequisites (Docker & Docker Compose)
- Environment setup
- Starting all services
- Database setup
- Verification

Once your local environment is running, return here for API usage, testing, and development workflows.

---

## 🔐 API Authentication

All API endpoints (except `/health`) require OAuth2 Bearer tokens.

**Quick Start (Recommended)**:
```bash
make token
```

**Manual Token Fetch**:
- Token Endpoint: `POST http://localhost:8080/realms/finagentx/protocol/openid-connect/token`
- See Service URLs section in onboarding guide for all endpoints

**Postman Setup**:
1. Import FastAPI collection: `http://localhost:8000/openapi.json`
2. Set collection authorization to "Bearer Token"
3. Use token from `make token` or manual fetch

> **Security**: Change default credentials in production. Access Keycloak admin console at http://localhost:8080

---

## 📦 Dependency Management

All dependencies are defined in `pyproject.toml` and locked in `uv.lock`. Dependencies are installed automatically when building Docker images.

### Adding Packages

To add a new package:

1. Edit `pyproject.toml` to add the package to the `dependencies` array
2. Rebuild the Docker image: `make build`
3. Restart services: `make restart`

For development dependencies, add to the `[dependency-groups]` section under `dev`.

### Common Tasks

| Task | Command |
|------|--------|
| Add a new library | Edit `pyproject.toml`, then `make build` |
| Rebuild after dependency changes | `make build` |
| Restart services | `make restart` |

> **Note:** All dependency management happens inside Docker containers. No local Python environment needed.

---

## 📁 Project Structure

```
finagentx/
├── src/                 # Main application code
│   ├── agents/         # AI agent implementations
│   ├── api/            # FastAPI application & routes
│   ├── db/             # Database models & connection
│   ├── workers/        # Celery background tasks
│   └── embeddings/     # Vector search & RAG
├── connectors/         # External service integrations
├── alembic/            # Database migrations
├── docker/             # Docker configurations
├── tests/              # Test suite
├── pyproject.toml      # Dependencies & project config
└── docker-compose.yml  # Service orchestration
```

---

## 🌐 API Server

The FastAPI server runs on port 8000. See Service URLs in onboarding guide for all endpoints.

### Key Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/documents` | Upload document |
| `POST` | `/api/v1/documents/search` | Search documents |
| `GET` | `/api/v1/tasks/{task_id}` | Check task status |

---

## � Background Workers (Celery)

The project uses **Celery** with **Redis** for asynchronous processing (document uploads, indexing, etc.).

### Key Tasks
- `process_file_for_embedding` - Extract text, create chunks, store in DB + FAISS
- `delete_by_filename` - Remove document from all storage layers
- `replace_document` - Replace existing document with new version

### Monitoring
Start with Flower: `make up-flower` → http://localhost:5555

---

## 🗄 Database Management

### Infrastructure vs Application Schema

FinAgentX separates database management into two layers:

**Infrastructure Layer** (`make db-bootstrap`):
- Creates PostgreSQL database, roles, and schemas
- Requires superuser privileges
- Runs once during initial setup
- Idempotent - safe to run multiple times

**Application Layer** (Alembic migrations):
- Creates and modifies tables, indexes, and constraints
- Runs as application user (no superuser needed)
- Runs on every deployment to keep schema up-to-date

> **Note:** `make setup` automatically runs both bootstrap and migrations. For manual operations, always run `make db-bootstrap` before `make db-migrate`.

### Alembic Commands

| Command | Description |
|---------|-------------|
| `make db-bootstrap` | Create database, roles, and schemas (infrastructure) |
| `make db-migrate` | Apply pending migrations (tables, indexes) |
| `make db-migration m="desc"` | Create new migration |
| `make db-downgrade` | Roll back last migration |
| `make db-history` | Show migration history |
| `make db-current` | Show current revision |
| `make db-check` | Verify models are in sync |

> **Tip:** API container auto-runs migrations on startup. Use `make db-*` for manual operations.

---

## � Docker Commands

Essential commands for managing your local environment:

| Command | Description |
|---------|-------------|
| `make up` | Start all services (builds images automatically) |
| `make down` | Stop all services (data persists in volumes) |
| `make clean` | **⚠️ Factory reset** - Deletes ALL data, volumes, and local images |
| `make restart` | Restart all services (`make down` + `make up`) |
| `make logs` | Follow logs for all services |
| `make logs s=api` | Follow logs for specific service |
| `make ps` | Show status of all containers |
| `make shell` | Open shell in API container |

> **Warning:** `make clean` is destructive. It removes all Docker volumes (database, uploads, FAISS index, etc.) and cannot be undone. Use `make down` for normal stops.

---

## �💻 Development Workflow

### Code Quality

> **Note**: You can run these manually, or let pre-commit hooks run them automatically when you commit.
```bash
make lint      # Run ruff linter with auto-fix
make format    # Run ruff formatter
make check     # Run all pre-commit hooks
```

### Testing
```bash
# Run tests inside the API container
docker compose run --rm api pytest              # Run all tests
docker compose run --rm api pytest -v           # Verbose output
docker compose run --rm api pytest --cov=src    # With coverage
```


---



---

## 📚 Additional Resources

* [uv Documentation](https://docs.astral.sh/uv/)
* [LangChain Documentation](https://python.langchain.com/docs/)
* [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
* [Ruff Documentation](https://docs.astral.sh/ruff/)
