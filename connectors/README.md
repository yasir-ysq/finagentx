# FinAgentX Connectors

A standalone connector system for integrating external services with FinAgentX. This package is completely independent from the main FinAgentX codebase.

## Features

- **Google Drive Connector**: Sync files and folders from Google Drive
- **Google Calendar Connector**: Sync events from Google Calendar
- **Content Deduplication**: SHA-256 hashing to avoid reprocessing unchanged content
- **Incremental Sync**: State management for efficient incremental updates
- **Independent Database Schema**: Uses separate `connectors` schema in PostgreSQL
- **OAuth2 Integration**: Optional OAuth2 authentication support

## Installation

```bash
cd connectors
pip install -e .
```

## Configuration

Create a `.env` file in the `connectors` directory:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Database (can use same database as main app)
CONNECTOR_DATABASE_URL=postgresql://postgres:password@localhost:5432/finagentx

# Google API
CONNECTOR_GOOGLE_CREDENTIALS_PATH=path/to/credentials.json
CONNECTOR_GOOGLE_DRIVE_FOLDER_ID=your_folder_id
CONNECTOR_GOOGLE_CALENDAR_ID=primary

# Index endpoint (FinAgentX API)
CONNECTOR_INDEX_ENDPOINT=http://localhost:8000
```

## Database Setup

Initialize the connectors database schema:

```bash
cd connectors
make db-migrate
```

## Usage

**Note**: All commands should be run from the `connectors` directory.

```bash
cd connectors
```

### Google Drive

```bash
# List folders
make list-drive-folders c=path/to/credentials.json

# Sync all files from a folder
make sync-drive c=path/to/credentials.json

# Sync from specific folder
python -m connectors drive sync --credentials path/to/creds.json --folder-id folder_id
```

### Google Calendar

```bash
# List calendars
make list-calendars c=path/to/credentials.json

# Sync events
make sync-calendar c=path/to/credentials.json

# Sync specific calendar
python -m connectors calendar sync --credentials path/to/creds.json --calendar-id calendar_id
```

### CLI Commands

```bash
# Show status
python -m connectors status

# Initialize database
python -m connectors init-db

# Run migrations
make db-migrate
```

## Architecture

The connectors system is designed to be completely independent:

- **No dependencies on main FinAgentX code** - Uses only its own modules
- **Separate configuration via `.env` file** - Independent from main app config
- **Isolated database schema (`connectors`)** - Separate schema in same database
- **Standalone CLI and package** - Can be installed and run independently
- **Independent OAuth2 configuration** - Optional auth for API calls

### Adding New Connectors

The package is structured to easily add new vendor connectors:

```
connectors/
├── google_connectors/   # Google-specific connectors
│   ├── drive.py
│   └── calendar.py
├── sap/                 # Future: SAP connectors
│   ├── __init__.py
│   └── finance.py
├── onedrive/            # Future: OneDrive connector
│   ├── __init__.py
│   └── sync.py
└── base.py              # Base connector class
```

Each connector:
1. Extends `BaseConnector` from `base.py`
2. Implements the `sync()` method
3. Uses `ConnectorState` for sync tokens
4. Uses `SyncManifest` for content deduplication
5. Calls `index_content()` to upload to FinAgentX FAISS index

## Database Schema

Uses a separate `connectors` schema with two tables:

- `connector_state`: Stores sync tokens and state
- `sync_manifest`: Stores content hashes for deduplication

## Docker Service

The connector runs as a separate Docker service. From the repo root:

```bash
# Build the connector image
make connector-build

# Run migrations
make connector-migrate

# Start with connector service
make up-connector

# Or from connectors/ directory
cd connectors
make build
make db-migrate
```

## Development

```bash
# Install in development mode (local)
make install

# Run tests (via Docker)
make test

# Format code
make format

# Lint code
make lint
```
