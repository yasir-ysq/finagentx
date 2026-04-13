# Connectors Package Architecture

## Overview

The `connectors` package is a **standalone client** for uploading data from external services to the FinAgentX FAISS index. It is completely independent from the main FinAgentX application code.

## Design Principles

1. **Zero dependencies on main app**: No imports from `src/api`, `src/embeddings`, `src/storage`, etc.
2. **Vendor-specific packages**: Each vendor (Google, SAP, OneDrive) gets its own sub-package
3. **Extensible architecture**: Easy to add new connectors following the same pattern
4. **Shared infrastructure**: All connectors use common base classes, state management, and deduplication

## Directory Structure

```
src/connectors/
├── pyproject.toml          # Standalone package definition
├── Makefile                # Convenience commands
├── README.md               # User documentation
├── ARCHITECTURE.md         # This file
├── CONNECTOR_TEMPLATE.md   # Guide for adding new connectors
├── .env.example            # Configuration template
├── alembic.ini             # Database migrations config
├── alembic/                # Database migrations
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 001_initial_connectors_schema.py
├── __init__.py
├── __main__.py             # Entry point for `python -m connectors`
├── base.py                 # BaseConnector, ConnectorState, SyncManifest
├── cli.py                  # Click-based CLI
├── config.py               # ConnectorConfig (Pydantic settings)
├── db/                     # Database models and utilities
│   ├── __init__.py
│   ├── database.py         # Engine, session management
│   └── models.py           # SQLAlchemy models
├── google_connectors/      # Google-specific connectors
│   ├── __init__.py
│   ├── drive.py            # GoogleDriveConnector
│   └── calendar.py         # GoogleCalendarConnector
├── verification.md         # Verification and testing guide
├── uv.lock                 # Dependency lock file
└── connectors.egg-info/    # Package installation info
```

## Core Components

### 1. BaseConnector (`base.py`)

Abstract base class that all connectors extend. Provides:

- **Database connection**: SQLAlchemy engine and session
- **State management**: Via `ConnectorState` class
- **Content deduplication**: Via `SyncManifest` class
- **OAuth2 support**: Optional authentication for API calls
- **Index upload**: `index_content()` method to upload to FinAgentX

```python
class BaseConnector(ABC):
    def __init__(self, config: ConnectorConfig | None = None)

    @abstractmethod
    def sync(self) -> None:
        """Implement this to sync data from external service"""
        pass

    def index_content(self, content: str | bytes, metadata: dict[str, Any]) -> None:
        """Upload content to FinAgentX FAISS index"""
        pass
```

### 2. ConnectorState (`base.py`)

Manages connector state and sync tokens for incremental synchronization.

```python
class ConnectorState:
    def get_state(self, key: str) -> str | None
    def set_state(self, key: str, value: str) -> None
```

Stores data in `connectors.connector_state` table:
- `connector_name`: Name of the connector class
- `key`: State key (e.g., "sync_token", "last_sync")
- `value`: State value
- `updated_at`: Timestamp

### 3. SyncManifest (`base.py`)

Content deduplication using SHA-256 hashing to avoid reprocessing unchanged content.

```python
class SyncManifest:
    def get_content_hash(self, content_id: str) -> str | None
    def set_content_hash(self, content_id: str, content_hash: str, metadata: dict | None) -> None
    def is_content_changed(self, content_id: str, content: bytes | str) -> bool
```

Stores data in `connectors.sync_manifest` table:
- `content_id`: Unique identifier (e.g., "drive:file_id", "calendar:event_id")
- `content_hash`: SHA-256 hash of content
- `metadata`: JSON metadata
- `updated_at`: Timestamp

### 4. ConnectorConfig (`config.py`)

Pydantic settings class for configuration. Uses `CONNECTOR_` prefix for environment variables.

Key settings:
- `database_url`: PostgreSQL connection string
- `keycloak_url`, `keycloak_realm`: OAuth2 settings
- `connector_oauth2_enabled`: Enable/disable OAuth2
- `google_credentials_path`: Path to Google service account JSON
- `index_endpoint`: FinAgentX API endpoint for uploading content

### 5. Database Schema

Uses a separate `connectors` schema in PostgreSQL:

```sql
CREATE SCHEMA connectors;

CREATE TABLE connectors.connector_state (
    connector_name VARCHAR(100),
    key VARCHAR(100),
    value TEXT,
    updated_at TIMESTAMP,
    PRIMARY KEY (connector_name, key)
);

CREATE TABLE connectors.sync_manifest (
    content_id VARCHAR(500) PRIMARY KEY,
    content_hash VARCHAR(64) NOT NULL,
    metadata TEXT,
    updated_at TIMESTAMP
);

CREATE TABLE connectors.alembic_version (
    version_num VARCHAR(32) PRIMARY KEY
);
```

## Vendor Packages

### Google Package (`google_connectors/`)

Contains Google-specific connectors:

- **`drive.py`**: GoogleDriveConnector
  - Syncs files from Google Drive
  - Supports folder filtering
  - Skips Google Workspace files (Docs, Sheets, etc.)
  - Uses incremental sync with page tokens

- **`calendar.py`**: GoogleCalendarConnector
  - Syncs calendar events
  - Supports multiple calendars
  - Syncs past 30 days and future 30 days
  - Formats events as text for indexing

### Future Vendors

Following the same pattern, you can add:

- **`sap/`**: SAP connectors (finance, HR, etc.)
- **`onedrive/`**: Microsoft OneDrive connector
- **`salesforce/`**: Salesforce CRM connector
- **`sharepoint/`**: SharePoint connector
- etc.

## Data Flow

```
External Service (Google Drive, SAP, etc.)
    ↓
Connector.sync()
    ↓
Check ConnectorState for last sync token
    ↓
Fetch new/changed data from external service
    ↓
For each item:
    ↓
Check SyncManifest if content changed (SHA-256)
    ↓
If changed:
    ↓
Format content as text + metadata
    ↓
BaseConnector.index_content()
    ↓
HTTP POST to FinAgentX API /api/v1/index/upload
    ↓
Content added to FAISS index
    ↓
Update ConnectorState with new sync token
```

## CLI Interface

The package provides a Click-based CLI:

```bash
# Main commands
python -m connectors init-db
python -m connectors status

# Google Drive
python -m connectors drive sync --credentials path/to/creds.json
python -m connectors drive list-folders

# Google Calendar
python -m connectors calendar sync --credentials path/to/creds.json
python -m connectors calendar list-calendars
```

## Installation & Usage

```bash
# From repo root - all commands run inside Docker containers

# Build connector image
make connector-build

# Run database migrations
make connector-migrate

# Configure
cp connectors/.env.example connectors/.env
# Edit connectors/.env with your settings

# Start connector service
make up-connector

# Sync data (runs inside container)
make -C connectors sync-drive c=path/to/credentials.json
make -C connectors sync-calendar c=path/to/credentials.json
```

## Adding a New Connector

Quick steps:
1. Create vendor package: `mkdir src/connectors/sap`
2. Create connector class extending `BaseConnector`
3. Implement `sync()` method
4. Add configuration to `config.py`
5. Add CLI commands to `cli.py`
6. Update dependencies in `pyproject.toml` if needed
7. Add Makefile targets for convenience

See `connector-template.md` for detailed instructions.

## Key Constraints

- **No imports from main app**: Only use modules within `connectors/`
- **Separate database schema**: Use `connectors` schema, not main app tables
- **Independent configuration**: Use `CONNECTOR_` prefixed env vars
- **Stateless execution**: Each sync can be run independently
- **Idempotent**: Running sync multiple times should be safe

## Dependencies

Minimal dependencies (no FastAPI, no main app dependencies):

- `sqlalchemy`: Database ORM
- `alembic`: Database migrations
- `psycopg2-binary`: PostgreSQL driver
- `pydantic`: Configuration management
- `httpx`: HTTP client for API calls
- `click`: CLI framework
- `rich`: Terminal formatting
- Vendor-specific SDKs (Google, SAP, etc.)

## Testing

```bash
cd src/connectors
make test
make test-coverage
```

## Maintenance

```bash
# Create new migration
make db-migration

# Run migrations
make db-migrate

# Clean up
make clean

# Lint/format
make lint
make format
```
