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
make install

# Configure environment
make env            # Create .env from template
make init-secrets   # Create secrets/ from template
# IMPORTANT: Populate .env and secrets/*.txt with required values

# Start all services except API (Postgres, Redis, Keycloak, etc.)
make up

# Setup database (one-time) - requires running Postgres from 'make up'
make db-bootstrap
make db-migrate

# Start API service (now safe with migrations)
make start-api

# Pull LLM model (one-time, if not auto-pulled)
make pull-ollama-llama3

# Verify API is running
curl http://localhost:8000/health
```

---

## 🚀 Production Deployment

For production deployments, use one of these approaches:

**Option 1: Auto-migration (recommended)**
```bash
# Direct docker-compose - migrations run automatically
docker compose up -d

# Or with monitoring
docker compose --profile flower up -d
```

**Option 2: Manual control**
```bash
# Explicitly control migration behavior
RUN_MIGRATIONS=true docker compose up -d
RUN_MIGRATIONS=false docker compose up -d
```

The API defaults to `RUN_MIGRATIONS=true` in production, ensuring schema consistency across deployments.

---

## ✅ Verify Installation

Open http://localhost:8000/health in your browser - you should see a `200 OK` response.

---

## 📚 Next Steps

Congratulations! 🎉 Your FinAgentX API is now running. For everything else:

- **[Developer Guide](developer.md)** - API usage, uploading documents, testing, making changes
- **[Main README](../README.md)** - Project overview

---

## 🆘 Quick Help

1. **Services won't start**: `make logs` to check errors
2. **Port conflicts**: Ensure ports 8000, 5432, 6379 are available
3. **Database issues**: Run `make db-bootstrap` if connection fails
4. **Ollama container issues**:
   - If ollama container fails to start, check if llama3 model is pulled
   - Run: `make pull-ollama-llama3`
   - Verify with: `docker exec ollama ollama list`
