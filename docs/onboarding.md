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
# Edit .env and secrets/*.txt with your API keys

# Start all services (includes Ollama)
make up

# Pull llama3 model in Ollama
docker exec ollama ollama pull llama3

# Setup database (one-time)
make db-bootstrap
make db-migrate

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

## 🆘 Quick Help

1. **Services won't start**: `make logs` to check errors
2. **Port conflicts**: Ensure ports 8000, 5432, 6379 are available
3. **Database issues**: Run `make db-bootstrap` if connection fails
