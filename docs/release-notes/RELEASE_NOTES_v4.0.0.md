# FinAgentX v4.0.0 – Connectors & External Integrations

> **Date:** 2026-05-20
> **Branch merged:** `release/v4.0.0` → `main`
> **Tag:** `v4.0.0`

---

## Overview

**FinAgentX v4.0.0** introduces the **Connectors** subsystem — a standalone package that syncs data from external platforms into the RAG pipeline. This release ships two production-ready connectors (Google Drive, Google Calendar) and a framework for building more.

This is a **major version bump** because:

- A new independently-deployed service (`connectors`) with its own database schema, migrations, and Docker profile is introduced.
- The project now requires additional secrets and configuration for connector OAuth flows.
- The AI coding assistant tooling and project governance (AGENTS.md, skills) fundamentally change the contributor workflow.

---

## What's New

### Connectors Package (`connectors/`)

A standalone Python package providing a framework for syncing external data sources into FinAgentX.

| Component | Purpose |
|---|---|
| `BaseConnector` | Abstract class — implement `sync()` to add a new connector |
| `ConnectorState` | Persists sync tokens (page tokens, change IDs) across runs |
| `SyncManifest` | SHA-256 content deduplication — avoids re-indexing unchanged files |
| `OAuthToken` | Per-user, per-provider OAuth credential storage |
| CLI (`cli.py`) | Click-based CLI with Rich logging for running connectors |

- Uses the `connectors` PostgreSQL schema (separate from the API's `finagentx` schema).
- Own Alembic migration environment at `connectors/alembic/`.
- Docker profile: `docker compose --profile connector up`.

### Google Drive Connector

- Lists and downloads files from Google Drive.
- Indexes file content into the RAG pipeline via the `/api/v1/documents/` endpoint.
- Supports **service account** and **user OAuth** authentication modes.
- Incremental sync via Drive change tokens.

### Google Calendar Connector

- Fetches calendar events within a configurable time window.
- Indexes event data (title, description, attendees, times) for RAG queries.
- Supports **service account** and **user OAuth** authentication modes.

### Google OAuth Setup Script

Interactive script (`connectors/scripts/google_oauth_setup.py`) that guides users through:
1. Registering OAuth client credentials.
2. Completing the consent flow.
3. Storing refresh tokens in the database.

### AI Coding Assistant Integration

- **AGENTS.md** — single source of truth for project rules, symlinked to all AI tool config locations.
- **Agent Skills** (`.agents/skills/`) — `db-migration`, `new-api-endpoint`, `new-connector`, `release`.
- **GitHub Copilot prompts** (`.github/copilot/prompts/`).
- Comprehensive guides for Claude Code, GitHub Copilot, and Windsurf Cascade.

### Documentation Suite

New architecture and developer docs:

- `docs/system-architecture.md`
- `docs/deployment-architecture.md`
- `docs/data-architecture.md`
- `docs/onboarding.md`
- `docs/release-process.md`
- `connectors/connector-architecture.md`
- `connectors/connector-template.md`

### Versioning & Release Tooling

- `scripts/bump_version.py` — bumps version across both `pyproject.toml` files.
- `scripts/check_version_sync.py` — pre-commit hook ensuring version parity.
- `pre-commit-config.yaml` with automated checks.

---

## What Changed

- Docker Compose includes the `connector` service behind `--profile connector`.
- Environment configuration consolidated into a single `.env` / `.env.example`.
- Ollama configuration updated for Docker networking (`host.docker.internal`).

---

## Bug Fixes & Improvements

- OAuth token refresh handling in FastAPI auth module.
- Documentation corrections and broken link fixes.

---

## Breaking Changes

| Change | Action Required |
|---|---|
| New `connectors` DB schema | Run `make -C connectors db-migrate` after upgrading |
| New secrets for Google OAuth | Add `CONNECTOR_GOOGLE_OAUTH_CLIENT_ID`, `CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET` to `.env` |
| Docker Compose topology change | Pull latest `docker-compose.yml`; connector is opt-in via `--profile connector` |

---

## Known Limitations

- Memory Manager (`src/memory/`) is scaffolded but not yet wired into agents or API endpoints.
- Agent modules (`src/agents/`) remain stubs — full agent orchestration is planned for a future release.
- Connector CLI does not yet support scheduled/cron-based sync (manual or Docker restart required).

---

## Full Changelog

See [CHANGELOG.md](../../CHANGELOG.md) for the complete list of changes.
