# FinAgentX – Private AI Companion for Financial Insights

**FinAgentX** is a personal AI-powered financial assistant that helps you track, analyze, and gain insights from your own financial data. It is designed to run privately and securely, allowing you to query your expenses, bank statements, paystubs, and other financial information using AI.

---

## Features

- **Personalized Financial Insights:** Ask questions about your personal expenses and receive AI-driven responses.
- **Data Integration:** Start with RAG (Retrieval-Augmented Generation) using your personal financial documents.
- **Private and Secure:** Runs on your own machine or cloud with private models; your data never leaves your control.
- **Expandable with Agents:** Future updates can include autonomous agents for tasks like budget tracking, bill reminders, or investment suggestions.
- **Deployable on HuggingFace Spaces:** Quickly share your private app securely if needed.

---

## Getting Started

### Prerequisites

- **Docker & Docker Compose** - Required for all services

### Quick Start

```bash
# Clone and setup
git clone git@github.com-personal:yasir-ysq/finagentx.git
cd finagentx

# First-time setup (5-10 min)
make setup
# For subsequent starts: make up

# Verify installation
make status
# For more detailed service status, run: docker compose ps

# 🎉 All services running!
```

**What `make setup` does:**
- Starts all services (API, PostgreSQL, Keycloak, Ollama)
- Creates database schema
- Runs database migrations
- Pulls LLM model
- Configures environment

**For subsequent starts, use:** `make up`

**Common commands:**
- `make build` - Build services only (without starting)
- `make up` - Build and start services (without migrations)
- `make down` - Stop services (data persists)
- `make ps` - Check service status
- `make logs` - View logs

📖 **For detailed setup and troubleshooting**, see our [Developer Onboarding Guide](docs/onboarding.md).

---

## 📚 Documentation

- **[Developer Onboarding Guide](docs/onboarding.md)** - Complete setup and troubleshooting
- **[End-to-End Usage](docs/end-to-end-usage.md)** - Upload, search, and RAG query walkthrough
- **[Developer Guide](docs/developer.md)** - API usage, testing, and development workflows
- **[System Architecture](docs/system-architecture.md)** - Overall system design and components
- **[Data Architecture](docs/data-architecture.md)** - Data models and storage patterns
- **[Deployment Architecture](docs/deployment-architecture.md)** - Production deployment guide
- **[Connectors](connectors/README.md)** - External service integration (Google Drive, Calendar)
- **[AI Coding Assistants](docs/ai-coding-assistants.md)** - Copilot, Windsurf, and Claude Code configuration

### API Reference

| Resource | URL | Port | Description |
|---|---|---|---|
| API Documentation | http://localhost:8000/docs | 8000 | Swagger UI docs |
| OpenAPI Spec | http://localhost:8000/openapi.json | 8000 | JSON API specification |
| Postman Collection | [`postman/`](postman/) | — | Pre-built collection and environment |

All API workflows (upload, search, RAG queries, task status) can be performed via **Swagger UI** or **Postman**. A ready-to-use Postman collection is checked into [`postman/`](postman/) — see its [README](postman/README.md) for import instructions. You can also generate a fresh collection by importing `http://localhost:8000/openapi.json` directly into Postman.
