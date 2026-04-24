---
description: Add a new FastAPI API endpoint with route, schemas, tests, and registration
mode: agent
---

# New API Endpoint

Use this prompt when you need to add a new REST endpoint to the FinAgentX API.

## Steps

1. **Ask the user** for:
   - Endpoint name and HTTP method(s) (GET, POST, PUT, DELETE)
   - URL path (e.g., `/api/v1/analytics`)
   - Purpose and request/response shape
   - Whether it needs database models or Celery tasks

2. **Create the route file** at `src/api/routes/<name>.py`:
   - Define `router = APIRouter()`
   - Add Pydantic request/response models at the top of the file (or in a separate `schemas.py` if complex)
   - Use `from logging_config import get_logger` for logging
   - Use `from db.database import SessionLocal` for DB access
   - Follow the patterns in `src/api/routes/documents.py` and `src/api/routes/rag.py`

3. **Register the router** in `src/api/main.py`:
   - Import the new route module in the `from api.routes import ...` line
   - Add `app.include_router(...)` with:
     - `prefix="/api/v1/<name>"`
     - `tags=["<name>"]`
     - `dependencies=_auth_deps` (all `/api/v1/*` routes require OAuth2)

4. **Add database models** (if needed) in `src/db/models.py`:
   - Use `__table_args__ = {"schema": "finagentx"}`
   - Use `datetime.now(UTC)` for timestamps, not `datetime.utcnow()`
   - After adding models, tell the user to run: `make db-migration m="add <table_name> table"`

5. **Add Celery tasks** (if needed) in `src/workers/tasks.py`:
   - Follow existing task patterns (shared_task decorator, DB session management)

6. **Write tests** in `tests/test_<name>.py`:
   - Test happy path and error cases
   - Use FastAPI TestClient

7. **Verify** by telling the user to run:
   ```bash
   make lint
   make format
   ```
