---
description: Create and run a database migration for the API or connectors
mode: agent
---

# Database Migration

Use this prompt when you've added or changed SQLAlchemy models and need to generate an Alembic migration.

## Steps

1. **Determine which package** the migration belongs to:
   - **API** (`src/db/models.py`) → uses `finagentx` schema, migrations in `alembic/`
   - **Connectors** (`connectors/db/`) → uses `connectors` schema, migrations in `connectors/alembic/`

2. **Verify the model changes** are correct:
   - API models: must have `__table_args__ = {"schema": "finagentx"}`
   - Connector models: must have `__table_args__ = {"schema": "connectors"}`
   - Use `datetime.now(UTC)` for new timestamp defaults

3. **Generate the migration**:
   - For API changes, tell the user:
     ```bash
     make db-migration m="<description>"
     ```
   - For connector changes, tell the user:
     ```bash
     make -C connectors db-migration
     ```

4. **Review the generated migration** file:
   - Check the auto-generated file in `alembic/versions/` (API) or `connectors/alembic/versions/` (connectors)
   - Verify the `upgrade()` and `downgrade()` functions look correct
   - Ensure it references the correct schema

5. **Apply the migration**:
   - For API:
     ```bash
     make db-migrate
     ```
   - For connectors:
     ```bash
     make -C connectors db-migrate
     ```

6. **Verify** the migration applied:
   - For API: `make db-current`
   - For connectors: `make -C connectors db-current`
