# Developer Onboarding Guide

Welcome to FinAgentX! This guide gets you up and running with a working API.

---

## 📋 Prerequisites

- **Docker & Docker Compose** - Required for running FinAgentX

---

## 🚀 Quick Start

```bash
# Clone and setup
git clone git@github.com-personal:yasir-ysq/finagentx.git
cd finagentx

# Setup environment (creates from templates)
cp .env.example .env
cp -r secrets.example secrets
# Note: Default values work out-of-the-box

# First-time setup: starts services, creates database, pulls LLM model (5-10 min)
make setup

# Quick verification
make ps
curl http://localhost:8000/health

# 🎉 All services running!

# Stop all services
make down

# Subsequent starts (data persists, no setup needed)
make up
```

---

## 💻 Optional: Local Development Setup

The virtual environment is **not required** for running FinAgentX with Docker. Everything can be run fully inside Docker containers, and the local virtual environment can be skipped altogether.

However, the project keeps a local virtual environment to speed up development workflows such as:

- Running pre-commit hooks
- Running tests locally for faster iteration
- Using `uv run` for local scripts and tooling

```bash
# Install uv (if not already installed)
brew install uv

# Install dependencies and create virtual environment
uv sync

# Activate the virtual environment (optional - uv auto-activates in most cases)
source .venv/bin/activate

# Install pre-commit hooks (runs linting/tests before pushes)
pre-commit install
```

> **Note:** Most commands use Docker (`make lint`, `make format`, `make check` all run in Docker containers). The local virtual environment is only for the pre-commit git hooks and running tests directly.

---

## 🚦 Branching Strategy (IMPORTANT)

> **Before you start coding:**
>
> - Always **check out the latest release branch** (e.g., `release/v4.0.0`) from origin.
> - **Create your feature branch from the latest release branch**, NOT from `main`.
>
> This ensures your work is properly isolated and follows the team’s release flow.
>
> For step-by-step instructions, see the [Release Process Guide](release-process.md).

---

## �🔄 Common Commands

| Command | Description |
|---------|-------------|
| `make setup` | **First-time setup** - Starts services, creates database, pulls LLM model |
| `make up` | **Start services** - Use after `make down` (data persists) |
| `make down` | **Stop services** - Containers stopped, data preserved in volumes |
| `make clean` | **⚠️ Factory reset** - Deletes ALL data (database, uploads, volumes) |
| `make logs` | **View logs** - Follow all service logs (or `make logs s=api` for specific service) |
| `make ps` | **Check status** - Show all running containers |

> **Warning:** `make clean` is destructive and cannot be undone. Always followed by `make setup` to start fresh.

---

## ✅ Verify Installation

### Core Services Health Check
```bash
# Check all containers are running and healthy
make ps

# Test API health endpoint
curl http://localhost:8000/health
# Expected: {"status": "healthy"} or similar 200 OK response

# Test Keycloak health
curl http://localhost:8080/health/ready
# Expected: UP status

# Test Redis connectivity
docker exec redis redis-cli ping
# Expected: PONG
```

### API & Authentication
```bash
# Get OAuth2 token (tests Keycloak integration)
make token
# Expected: JSON response with access_token

# Test protected API endpoint with token
export TOKEN=$(make token | jq -r .access_token)
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/
# Expected: API response or empty endpoints list
```

### Database Verification
```bash
# Check database tables were created
docker exec -it finagentx-postgres-1 psql -U finagentx_app_user -d finagentx_developer -c "\dt finagentx.*"
# Expected: List of migrated tables in finagentx schema (document_metadata, document_chunks, etc.)

# Verify migration history
make db-current
# Expected: Shows current Alembic revision
```

### Background Services
```bash
# Check Celery worker status
docker exec api celery -A workers.celery_app inspect active
# Expected: Empty list or active tasks

# Test Traefik dashboard
curl http://localhost:8081/dashboard/
# Expected: Traefik UI accessible
```

### Browser Verification
**API Documentation**: Open http://localhost:8000/docs - should show Swagger UI

**Keycloak Admin Console**:
1. Open http://localhost:8080/admin
2. Login with admin/admin (will force password change)
3. Verify "finagentx" realm exists
4. Check that "finagentx-api" client is configured

**Traefik Dashboard**: Open http://localhost:8081 - should show service routing

---

## 📚 Next Steps

Congratulations! 🎉 Your FinAgentX API is now running. For everything else:

- **[Developer Guide](developer.md)** - API usage, uploading documents, testing, making changes
- **[Main README](../README.md)** - Project overview

---

## � Service URLs & Ports

Quick reference for all running services after `make up`:

| Service | URL | Port | Description |
|---------|-----|------|-------------|
| **FinAgentX API** | http://localhost:8000 | 8000 | Main API server |
| **API Health Check** | http://localhost:8000/health | 8000 | Service health status |
| **API Documentation** | http://localhost:8000/docs | 8000 | Swagger UI docs |
| **OpenAPI Spec** | http://localhost:8000/openapi.json | 8000 | JSON API specification |
| **Keycloak Admin** | http://localhost:8080 | 8080 | Identity provider admin console |
| **Traefik Dashboard** | http://localhost:8081 | 8081 | Reverse proxy monitoring |
| **Flower (Celery)** | http://localhost:5555 | 5555 | Task monitoring (with `make up-flower`) |
| **PostgreSQL** | localhost:5432 | 5432 | Database (use `docker exec` to connect) |
| **Redis** | localhost:6379 | 6379 | Message broker |

### Default Credentials

| Service | Username | Password | Where to find |
|---------|----------|----------|---------------|
| **Keycloak Admin** | `admin` | `admin` | `.env` (`KC_ADMIN_USER`, `KC_ADMIN_PASSWORD`) |
| **PostgreSQL** | `finagentx_app_user` | *see secrets* | `secrets/pg_password.txt` |

### Common Endpoints

- **Token Endpoint**: `POST http://localhost:8080/realms/finagentx/protocol/openid-connect/token`
- **OpenAPI Spec**: `http://localhost:8000/openapi.json`

---

## 🆘 Quick Help

1. **Services won't start**: `make logs` to check errors
2. **Port conflicts**: Ensure ports 8000, 5432, 6379, 8080 are available
3. **First-time setup**: Always use `make setup` for initial setup (creates database schemas & tables)
4. **After `make down`**: Use `make up` to restart (data persists in Docker volumes)
5. **Fresh start needed**: Run `make clean` then `make setup` (WARNING: deletes all data)
6. **Database issues**: If schemas/tables are missing, run `make db-bootstrap` then `make db-migrate`
7. **Ollama container issues**:
   - If ollama container fails to start, check if llama3 model is pulled
   - Run: `make pull-ollama-llama3`
   - Verify with: `docker exec ollama ollama list`
