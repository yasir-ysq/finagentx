# FinAgentX – Project Rules for Claude Code
# ============================================================
# These rules are automatically loaded every session.
# Keep in sync with `.windsurfrules` (Windsurf) and `.github/copilot-instructions.md` (Copilot).

## Project Overview
FinAgentX is a financial AI agent platform with:
- **FastAPI** backend (`src/`) serving REST APIs for document ingestion, RAG, and task management
- **Celery** workers for async document processing (embedding, indexing)
- **Connectors** (`connectors/`) — a separate Python package/service for external integrations (Google Drive, Calendar, etc.)
- **PostgreSQL** for metadata; **FAISS** for vector search; **Redis** as Celery broker
- **Keycloak + OAuth2 Proxy + Traefik** for authentication
- **Ollama** (llama3) as the default LLM provider

## Architecture Rules
- The API (`src/`) and Connectors (`connectors/`) are **separate packages** with separate `pyproject.toml`, `alembic.ini`, and virtual environments.
- Shared code lives in `shared/` (e.g., `build_database_url`, `resolve_password_from_file`). Do not duplicate logic between `src/` and `connectors/`.
- The API uses the `finagentx` Postgres schema; connectors use the `connectors` schema. Never mix schemas.
- All Docker services are defined in the root `docker-compose.yml`. Connector uses `--profile connector`.

## Code Style & Conventions
- **Python 3.12+** — use modern syntax (`str | None`, not `Optional[str]`; `dict[str, Any]`, not `Dict`).
- **Ruff** for linting and formatting. Do not configure or use Black/isort separately.
- **pydantic-settings** (`BaseSettings`) for all configuration classes. Follow the `*_FILE` secret pattern (Docker secrets convention).
- Use `AliasChoices` in connector config for `CONNECTOR_*` → unprefixed fallback.
- FastAPI routes live in `src/api/routes/`. Each route file defines a single `router = APIRouter()`.
- All `/api/v1/*` routes require OAuth2 auth via `require_oauth2_token` dependency. `/health` is excluded.
- SQLAlchemy models are in `src/db/models.py` (API) and `connectors/db/` (connectors).
- Celery tasks live in `src/workers/tasks.py`.
- Use `from logging_config import get_logger` for API logging; `logging.getLogger(__name__)` for connectors.

## Database & Migrations
- Alembic manages migrations. API migrations are in `alembic/`; connector migrations are in `connectors/alembic/`.
- Always use `make db-migration m="description"` (API) or `make -C connectors db-migration` (connectors) to generate migrations. Never hand-write migration files.
- New tables in the API must use `__table_args__ = {"schema": "finagentx"}`.
- New tables in connectors must use `__table_args__ = {"schema": "connectors"}`.

## Connectors
- All connectors extend `BaseConnector` from `connectors/base.py`.
- Connectors must implement the `sync()` method.
- Use `ConnectorState` for sync tokens; `SyncManifest` for content deduplication via SHA-256.
- Use `self.index_content(content, metadata)` to push content to the API's `/api/v1/documents/` endpoint.
- CLI is Click-based in `connectors/cli.py`. Add new vendor commands as `@cli.group()`.
- Connector env vars use the `CONNECTOR_` prefix.

## Secrets & Environment
- **Never hardcode secrets.** Use `secrets/` directory (gitignored) with `*_FILE` env vars.
- `.env` files are gitignored. Use `.env.example` as the template.
- When adding new secrets, update both `.env.example` and `secrets.example/`.

## Docker & Make
- `Makefile` (root) wraps Docker Compose commands for the API and infra services.
- `connectors/Makefile` wraps Docker Compose commands for the connector service.
- Most commands run inside Docker containers, not on the host. Exceptions: `uv sync`, `pre-commit`, Google OAuth setup.
- Use `$(RUN)` pattern (one-off container with `RUN_MIGRATIONS=false`) for DB and utility commands.

## Testing
- Tests use **pytest**. API tests go in `tests/`; connector tests go in `connectors/tests/`.
- Pre-push hook runs pytest automatically.
- Run `make lint` and `make format` before committing.

## Release Process
- Follow the Release Branch methodology documented in `docs/release-process.md`.
- Version is in both `pyproject.toml` (root) and `connectors/pyproject.toml`. Always bump both with `uv run python scripts/bump_version.py <version>`.
- Pre-commit hook `check-version-sync` ensures versions stay in sync.
- Update `CHANGELOG.md` and create `docs/release-notes/RELEASE_NOTES_v*.md` for each release.

## Custom Commands & Skills
- This project provides custom slash commands in `.claude/commands/`. Use `/project:command-name` to invoke them.
- Equivalent commands exist for Windsurf (`.windsurf/workflows/`) and Copilot (`.github/copilot/prompts/`).
- **Agent Skills** (`.claude/skills/` workspace, `~/.claude/skills/` global) are richer, auto-discovered capability bundles (`SKILL.md` + optional templates/scripts). They follow the open [Agent Skills standard](https://agentskills.io), also implemented by GitHub Copilot (`.github/skills/`) and Windsurf Cascade (`.windsurf/skills/`); a skill placed under `.agents/skills/` is discovered by both Copilot and Windsurf for cross-agent portability.
- See `docs/claude-code-guide.md` and `docs/ai-coding-assistants.md` for details.

## What NOT To Do
- Do not import from `src/` inside `connectors/` or vice versa (except `shared/`).
- Do not add new Docker services without updating the root `docker-compose.yml` and `Makefile`.
- Do not create new `.env` files; add variables to the existing `.env` / `.env.example`.
- Do not use `datetime.utcnow()` for new code — use `datetime.now(UTC)` instead (existing code may still use the old pattern).
