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

# Install dependencies (1-2 min)
make install

# Setup environment (creates from templates)
make env            # .env.example → .env
make init-secrets   # secrets.example/ → secrets/
# Note: Default values work out-of-the-box

# Start services (5-10 min first run)
make up

# Setup database (wait for Postgres healthy)
make db-bootstrap
make db-migrate

# Start API with migrations
make start-api

# Pull LLM model (one-time)
make pull-ollama-llama3

# Quick verification
make ps
curl http://localhost:8000/health

# 🎉 All services running!
```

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
docker exec -it postgres psql -U finagentx_app_user -d finagentx -c "\dt"
# Expected: List of migrated tables (alembic_version, etc.)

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

## �🆘 Quick Help

1. **Services won't start**: `make logs` to check errors
2. **Port conflicts**: Ensure ports 8000, 5432, 6379 are available
3. **Database issues**: Run `make db-bootstrap` if connection fails
4. **Ollama container issues**:
   - If ollama container fails to start, check if llama3 model is pulled
   - Run: `make pull-ollama-llama3`
   - Verify with: `docker exec ollama ollama list`
