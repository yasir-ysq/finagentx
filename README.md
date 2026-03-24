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

- Docker & Docker Compose
- OpenAI API key (or other LLM API key)
- Optional: HuggingFace account for deployment

### Quick Start with Docker

FinAgentX runs entirely in Docker for consistency and proper service orchestration.

```bash
git clone git@github.com-personal:yasir-ysq/finagentx.git
cd finagentx

# Start core services (API, Worker, Postgres, Redis)
make up

# Start with monitoring (Flower)
make up-flower

# Start with connector service
make up-connector

# Or start everything at once
make up && make up-flower && make up-connector
```

📖 **New Developers?** Check out our [Developer Onboarding Guide](docs/onboarding.md) for a complete walkthrough.

### Local Development

For local development without Docker:

```bash
# Install dependencies
pip install -e .

# Set up environment
cp .env.example .env
# Edit .env with your API keys and settings

# Run database migrations
alembic upgrade head

# Start the API server
python -m src.main
