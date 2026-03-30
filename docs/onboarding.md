# Developer Onboarding Guide

Welcome to FinAgentX! This guide gets you up and running with a working API.

---

## 📋 Prerequisites

- **Docker & Docker Compose** - Required for local development
- **Python 3.12+** - For local tooling

---

## 🚀 Quick Start

```bash
# Clone and setup
git clone git@github.com-personal:yasir-ysq/finagentx.git
cd finagentx

# Install local dependencies (for IDE support, pre-commit hooks)
make install

# Configure environment (creates from templates)
make env            # .env.example → .env
make init-secrets   # secrets.example/ → secrets/
# IMPORTANT: Edit .env and secrets/*.txt with required values

# Start core services (Postgres, Redis, Keycloak) without API
make up

# Setup database (one-time, after Postgres is running)
make db-bootstrap   # Create app user and database
make db-migrate     # Run Alembic migrations

# Start API service (now safe with migrations)
make start-api

# Pull LLM model (one-time, if not auto-pulled)
make pull-ollama-llama3

# Verify API is running
curl http://localhost:8000/health
```

---

## ✅ Verify Installation

Open http://localhost:8000/health in your browser - you should see a `200 OK` response.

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

## �🆘 Quick Help

1. **Services won't start**: `make logs` to check errors
2. **Port conflicts**: Ensure ports 8000, 5432, 6379 are available
3. **Database issues**: Run `make db-bootstrap` if connection fails
4. **Ollama container issues**:
   - If ollama container fails to start, check if llama3 model is pulled
   - Run: `make pull-ollama-llama3`
   - Verify with: `docker exec ollama ollama list`
