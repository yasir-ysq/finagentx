# FinAgentX Connectors

A standalone, extensible connector system for integrating external services with FinAgentX. This package provides a framework for building connectors that sync data from various sources into the FinAgentX knowledge base.

## Overview

The connectors system is designed to be:

- **Independent**: Completely separate from main FinAgentX codebase
- **Extensible**: Easy to add new connectors following standard patterns
- **Efficient**: Built-in deduplication and incremental sync
- **Secure**: OAuth2 authentication with per-user token management
- **Scalable**: Separate database schema and Docker service

## Available Connectors

Each connector has its own dedicated folder with specific documentation:

- **[Google Drive](./google_drive/README.md)** - Sync files and folders from Google Drive
- **[Google Calendar](./google_calendar/README.md)** - Sync calendar events

## Quick Start

### Prerequisites

**Docker is required** - Connectors run as a Docker service alongside the main FinAgentX stack. All execution happens inside containers.

### Configuration

**All connector settings use the `CONNECTOR_*` prefix** and are configured in:

1. **`connectors/.env` file** - Single source of truth for ALL connector config:
   - Google OAuth client ID and secret file path
   - Google Drive folder ID, Calendar ID
   - All other connector-specific settings
   - See `connectors/.env.example` for full reference

2. **Root `.env` file** - No `CONNECTOR_*` vars needed here.
   - DB settings (`PG_HOST`, `POSTGRES_DB`, `APP_DB_USER`, `APP_DB_PASSWORD_FILE`) are
     inherited automatically by `ConnectorConfig` via `AliasChoices`.

3. **`docker-compose.yml`** - Docker overrides only:
   - DB host/port (switched to Docker service names)
   - Secret file paths (mapped to `/run/secrets/`)

**Setup steps:**

1. **Configure connector settings in `connectors/.env`**:

```bash
cp connectors/.env.example connectors/.env
# Edit connectors/.env — set your Google OAuth client ID and secret file path
CONNECTOR_GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET_FILE=/path/to/secrets/google_oauth_client_secret.txt
CONNECTOR_GOOGLE_AUTH_MODE=oauth
```

2. **Set up Google OAuth client secret**:

```bash
# Copy secrets template if not already done
cp -r secrets.example secrets

# Add your Google OAuth client secret
echo "your-client-secret" > secrets/google_oauth_client_secret.txt
```

**Configuration Pattern:**
- ✅ **All CONNECTOR_* settings** → `connectors/.env` (one place)
- ✅ **DB settings** → Root `.env` (inherited automatically, no duplication)
- ✅ **Secrets** → `secrets/` directory (never committed)
- ✅ **Docker overrides** → `docker-compose.yml` environment block

### Running with Docker

Run connector tasks either from repo root or from `connectors/`:
- Repo root: use root Makefile wrapper targets prefixed with `connector-`.
- `connectors/`: use native targets from `connectors/Makefile`.

Root `connector-*` targets map to corresponding targets in `connectors/Makefile`.

```bash
# From repo root
make connector-build      # Build connector image
make connector-db-migrate    # Run database migrations
make connector-up        # Start all services including connector
```

#### Verify Configuration

**Before running any sync operations**, verify your connector configuration is correct:

This command spins up the connector service temporarily, runs a status check against the connectors package, and then cleans up the container afterward.

```bash
docker compose --profile connector run --rm connector python -m connectors status
```

This displays a configuration summary table. **Check the following**:

✅ **Database URL** - Should point to `postgres:5432` (Docker service)
✅ **Google Auth Mode** - Should be `oauth` (not `service_account` for personal data)
✅ **OAuth Client ID** - Should show your Google OAuth client ID
✅ **OAuth Client Secret** - Should show `***` (indicates secret is loaded)
✅ **OAuth Tokens** - Should say `Stored in PostgreSQL database`
✅ **Index Endpoint** - Should point to `http://localhost:8000` or `http://api:8000`

**If any values are missing or incorrect:**
- Check your `connectors/.env` file for connector-specific settings
- Check `secrets/google_oauth_client_secret.txt` exists
- Verify main `.env` file has database and OAuth2 settings
- Rebuild the connector image: `make connector-build`

**Once configuration is verified**, proceed to sync commands (see individual connector READMEs below).

## Google OAuth Setup

**Important:** The connector runs inside Docker and cannot open a browser for OAuth authentication. You must run the OAuth flow locally first to store tokens in PostgreSQL.

### Prerequisites

1. **Google Cloud Project** with Drive and/or Calendar APIs enabled
2. **OAuth 2.0 Client ID** (Desktop app type)
3. **Google OAuth credentials** configured in environment variables and secrets
4. **PostgreSQL database** running (via `docker compose up -d postgres`)

### Step 1: Configure OAuth Client Credentials

1. Go to [Google Cloud Console - Credentials](https://console.cloud.google.com/apis/credentials)
2. Click **"Create Credentials"** → **"OAuth client ID"**
3. Choose **"Desktop app"** as application type
4. Copy the **Client ID** and **Client Secret**
5. Add to your configuration:
   - Set `CONNECTOR_GOOGLE_OAUTH_CLIENT_ID` in `connectors/.env`
   - Set client secret in `secrets/google_oauth_client_secret.txt`

### Step 2: Run OAuth Flow Locally

The OAuth flow must run on your local machine (not in Docker) because it needs to open a browser. **Tokens are stored directly in PostgreSQL.**

Run from the **repo root** using `connector-` prefixed targets, or `cd connectors` and run the same targets directly without the prefix:

```bash
# Ensure database is running
docker compose up -d postgres

# Run database migrations
make connector-db-migrate

# Run the OAuth setup script (syncs dependencies first, then opens browser)
make connector-google-oauth-setup email=your@email.com

# For specific providers
make connector-google-oauth-setup provider=google_drive email=your@email.com
make connector-google-oauth-setup provider=google_calendar email=your@email.com
```

This will:
- Sync local dependencies with `uv sync` (if not already synced)
- Open a browser window for Google sign-in
- **Save OAuth tokens directly to PostgreSQL** (`connectors.oauth_tokens` table)
- Tokens are stored per user and provider

### Step 3: Use Tokens with Connector

Once tokens are in the database, the connector can use them:

```bash
# Sync Google Drive
make connector-sync-drive email=your@email.com

# Sync Google Calendar
make connector-sync-calendar email=your@email.com
```

### Alternative: Service Account (Recommended for Production)

For server-side applications, use a service account instead of OAuth:

1. Create a service account in Google Cloud Console
2. Download the JSON key file
3. Set in `connectors/.env`:
   ```bash
   CONNECTOR_GOOGLE_AUTH_MODE=service_account
   CONNECTOR_GOOGLE_CREDENTIALS_PATH=/path/to/service-account-key.json
   ```
4. Share your Drive/Calendar with the service account email

### Troubleshooting OAuth

**"Browser not opening"**
- The OAuth flow must run **outside Docker** on your local machine
- Use the `scripts/google_oauth_setup.py` script directly

**"Invalid client secret"**
- Make sure you created OAuth client credentials with "Desktop app" type
- Verify `CONNECTOR_GOOGLE_OAUTH_CLIENT_ID` is set in `connectors/.env`
- Verify client secret is in `secrets/google_oauth_client_secret.txt`

**"Tokens not found in database"**
- Run the OAuth setup script first: `python scripts/google_oauth_setup.py --user-email <email> --provider google`
- Ensure PostgreSQL is running: `docker compose up -d postgres`
- Check database migrations are applied: `make -C connectors db-migrate`
- Verify tokens in database: `docker compose exec postgres psql -U postgres -d finagentx -c "SELECT provider, user_email, is_active FROM connectors.oauth_tokens;"`

**"Access denied"**
- Make sure you're signing in with the correct Google account
- Check that the APIs (Drive/Calendar) are enabled in your Google Cloud project

**"Database connection error"**
- Ensure PostgreSQL is running and accessible
- Check database credentials in `.env` file
- Verify network connectivity between script and database

## Integration Patterns

All connectors follow standardized patterns to ensure consistency and maintainability.

### Base Connector Architecture

Every connector must extend the `BaseConnector` class and implement required methods:

```python
from connectors.base import BaseConnector

class MyConnector(BaseConnector):
    """Connector for MyService."""

    def __init__(self, config=None):
        super().__init__(config)
        # Initialize your service client
        self.client = self._setup_client()

    def sync(self) -> None:
        """Main sync method - must be implemented."""
        # 1. Fetch data from external service
        # 2. Process each item
        # 3. Check for changes using manifest
        # 4. Index new/changed content
        # 5. Update sync state
        pass
```

### Core Components

#### 1. ConnectorState - Sync State Management

Stores connector-specific state (sync tokens, timestamps, counters):

```python
# Get state
sync_token = self.state.get_state("sync_token")
last_sync = self.state.get_state("last_sync")

# Set state
self.state.set_state("sync_token", new_token)
self.state.set_state("last_sync", datetime.utcnow().isoformat())
```

**Use cases:**
- Pagination tokens for incremental sync
- Last sync timestamps
- Counters (files processed, errors, etc.)

#### 2. SyncManifest - Content Deduplication

Tracks content hashes to avoid reprocessing unchanged data:

```python
# Check if content changed
content_id = f"myservice:{item_id}"
if self.manifest.is_content_changed(content_id, content_bytes):
    # Content is new or modified - process it
    self.index_content(content_bytes, metadata)
else:
    # Content unchanged - skip
    logger.debug(f"Item unchanged: {item_id}")
```

**How it works:**
- Computes SHA-256 hash of content
- Compares with stored hash
- Automatically updates hash if changed
- Returns `True` if content is new or modified

#### 3. Content Indexing

`BaseConnector.index_content()` automatically selects the right indexing path based on content type:

| Content type | API endpoint | Behaviour |
|---|---|---|
| `str` (text, events, notes) | `POST /api/v1/documents/ingest` (JSON) | No file written to disk. Upserts by stable `source_id`. |
| `bytes` (Drive files, PDFs) | `POST /api/v1/documents/` (multipart) | Saved to file storage, then embedded. |

```python
metadata = {
    "source": "myservice",      # used to build source_id
    "event_id": item_id,        # or "file_id" — used to build source_id
    "title": item_title,
    "url": item_url,
    # ... other metadata
}

# Text/structured content (calendar events, emails, notes)
# → routes to POST /api/v1/documents/ingest
# → source_id = "myservice:<event_id>"  (stable, upsert-safe)
self.index_content(text_content, metadata)

# Binary content (Drive files)
# → routes to POST /api/v1/documents/ (file upload)
self.index_content(file_bytes, metadata)
```

The `source_id` is derived from `metadata["source"]` + `metadata["event_id"]` (or `file_id`, or `title` as fallback). Re-syncing the same event is safe — existing vectors and chunks are replaced automatically.

### Standard Connector Pattern

Follow this pattern when implementing a new connector:

```python
class MyServiceConnector(BaseConnector):
    """Connector for MyService."""

    def __init__(self, config=None):
        super().__init__(config)
        self.client = self._setup_client()

    def _setup_client(self):
        """Initialize the external service client."""
        # Setup authentication and return client
        pass

    def sync(self) -> None:
        """Sync data from MyService."""
        logger.info("Starting MyService sync...")

        try:
            # 1. Get sync state
            sync_token = self.state.get_state("sync_token")

            # 2. Fetch items (with pagination)
            items_processed = 0
            page_token = sync_token

            while True:
                # Fetch page of items
                response = self.client.list_items(page_token=page_token)
                items = response.get("items", [])

                # Process each item
                for item in items:
                    self._process_item(item)
                    items_processed += 1

                # Check for more pages
                page_token = response.get("nextPageToken")
                if not page_token:
                    break

            # 3. Update sync state
            self.state.set_state("sync_token", page_token or "complete")
            self.state.set_state("items_synced", str(items_processed))

            logger.info(f"Sync completed. Processed {items_processed} items.")

        except Exception as e:
            logger.error(f"Sync failed: {e}")
            raise

    def _process_item(self, item: dict) -> None:
        """Process a single item."""
        item_id = item["id"]

        # Get or generate content
        content = self._get_item_content(item)

        # Check if changed
        content_id = f"myservice:{item_id}"
        if not self.manifest.is_content_changed(content_id, content):
            logger.debug(f"Item unchanged: {item_id}")
            return

        # Prepare metadata
        metadata = {
            "source": "myservice",
            "item_id": item_id,
            "title": item.get("title"),
            # ... other fields
        }

        # Index the content
        self.index_content(content, metadata)
        logger.info(f"Indexed item: {item_id}")
```

### Authentication Pattern

#### OAuth 2.0 (User Authentication)

Connectors use OAuth 2.0 for user authentication. **All tokens are stored in PostgreSQL** (`connectors.oauth_tokens` table):

```python
def _setup_client(self):
    """Setup client with OAuth."""
    # Load existing tokens from database
    credentials = self._get_oauth_credentials()
    return build("service", "v1", credentials=credentials)

def _get_oauth_credentials(self):
    """Get OAuth credentials with automatic token refresh."""
    # 1. Load tokens from database (by provider + user_email)
    tokens = self._load_oauth_tokens_from_db()

    if tokens:
        credentials = OAuthCredentials.from_authorized_user_info(tokens, SCOPES)
        # 2. Refresh if expired
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            self._save_oauth_tokens_to_db(credentials)
        return credentials

    # 3. No tokens found - user must run setup script
    logger.error(
        f"No OAuth tokens found in database for user {self.user_email}. "
        "Run 'python scripts/google_oauth_setup.py --user-email <email> --provider <provider>' to set up OAuth tokens."
    )
    return None
```

**Key Points:**
- OAuth app credentials (client ID/secret) are configured in `.env`
- Per-user access tokens are **stored only in PostgreSQL** (`connectors.oauth_tokens` table)
- Tokens are automatically refreshed when expired
- Users authenticate once using `google_oauth_setup.py`; tokens persist across syncs
- No file-based token storage for security and scalability

## Database Schema

The connectors use a separate `connectors` schema with these tables:

### connector_state
Stores connector-specific state:
- `connector_name`: Name of the connector class
- `key`: State key (e.g., "sync_token", "last_sync")
- `value`: State value (string)
- `updated_at`: Last update timestamp

### sync_manifest
Stores content hashes for deduplication:
- `content_id`: Unique identifier (format: `{source}:{item_id}`)
- `content_hash`: SHA-256 hash of content
- `metadata`: JSON metadata about the content
- `updated_at`: Last update timestamp

### oauth_tokens
Stores OAuth tokens per user and provider:
- `provider`: Service provider (e.g., "google_drive", "google_calendar")
- `user_email`: User's email address (composite primary key with provider)
- `access_token`: OAuth access token
- `refresh_token`: OAuth refresh token for automatic renewal
- `client_id`: OAuth client ID used for this token
- `client_secret`: OAuth client secret used for this token
- `scopes`: Comma-separated list of granted scopes
- `expires_at`: Token expiration timestamp
- `is_active`: Whether the token is currently active
- `created_at`: When the token was first created
- `updated_at`: Last update timestamp

## Adding a New Connector

Follow these steps to add a new connector:

### 1. Create Connector Folder

```bash
mkdir connectors/my-service
cd connectors/my-service
```

### 2. Create Package Files

```
my-service/
├── __init__.py          # Export connector class
├── connector.py         # Main connector implementation
└── README.md           # Connector-specific documentation
```

### 3. Implement Connector Class

In `connector.py`:

```python
from ..base import BaseConnector

class MyServiceConnector(BaseConnector):
    def __init__(self, config=None):
        super().__init__(config)
        self.client = self._setup_client()

    def _setup_client(self):
        # Initialize service client
        pass

    def sync(self) -> None:
        # Implement sync logic
        pass
```

### 4. Add Configuration

Update `config.py` to add connector-specific settings:

```python
@property
def myservice_api_key(self) -> str:
    return os.getenv("CONNECTOR_MYSERVICE_API_KEY", "")
```

### 5. Add CLI Commands

Update `cli.py` to add commands for your connector:

```python
@cli.group()
def myservice():
    """MyService commands."""
    pass

@myservice.command()
def sync():
    """Sync data from MyService."""
    connector = MyServiceConnector()
    connector.sync()
    connector.close()
```

### 6. Write Documentation

Create `my-service/README.md` with:
- Features overview
- Authentication setup
- Configuration options
- Usage examples
- Troubleshooting guide

### 7. Update Main README

Add your connector to the "Available Connectors" section above.

## Docker Service

The connector runs as a separate Docker service with the `--profile connector` flag.

### From Repo Root

```bash
make connector-build      # Build connector image
make connector-migrate    # Run database migrations
make connector-up        # Start all services + connector

# Run connector commands
docker compose --profile connector run --rm connector <command>
```

### From connectors/ Directory

```bash
make build               # Build connector image
make db-migrate         # Run database migrations

# Run specific connector commands (see connector-specific READMEs)
make sync-drive         # Sync Google Drive
make sync-calendar      # Sync Google Calendar
```

### Environment Variables in Docker

All shared settings are configured in `docker-compose.yml` connector service:
- Database connection (via `CONNECTOR_PG_HOST=postgres`, secrets)
- OAuth2 settings (via main `.env` and secrets)
- Index endpoint (via `CONNECTOR_INDEX_ENDPOINT`)

See `@/Users/a80849875/code/finagentx/docker-compose.yml:266-295` for full configuration.

## Development

### Development

All development happens inside Docker containers:

```bash
# Build and run in Docker
make connector-build
docker compose --profile connector run --rm connector python -m connectors status

# Run tests in container
docker compose --profile connector run --rm connector pytest

# Format code
make format

# Lint code
make lint
```

## Configuration Reference

### Shared Settings (from main .env and docker-compose.yml)

**Database** - Set in `docker-compose.yml` connector service:
- `CONNECTOR_PG_HOST`: postgres (Docker service name)
- `CONNECTOR_PG_PORT`: 5432
- `CONNECTOR_APP_DB_USER`: From `APP_DB_USER` in main `.env`
- `CONNECTOR_POSTGRES_DB`: From `POSTGRES_DB` in main `.env`
- Password: Via Docker secret `/run/secrets/pg_password`

**OAuth2/Keycloak** - Set in `docker-compose.yml` and main `.env`:
- `CONNECTOR_OAUTH2_ENABLED`: false (set in docker-compose)
- `CONNECTOR_OAUTH2_CLIENT_ID`: From `OAUTH2_CLIENT_ID` in main `.env`
- `CONNECTOR_KEYCLOAK_URL`: http://keycloak:8080 (Docker service)
- `CONNECTOR_KEYCLOAK_REALM`: From `KEYCLOAK_REALM` in main `.env`
- Client secret: Via Docker secret `/run/secrets/oauth2_client_secret`

**Index Endpoint** - Set in `docker-compose.yml`:
- `CONNECTOR_INDEX_ENDPOINT`: http://api:8000 (Docker service)

### Connector-Specific Settings

**Google OAuth** (for user authentication):
- `CONNECTOR_GOOGLE_OAUTH_CLIENT_ID`: Set in `connectors/.env` (not a secret, safe to commit)
- `CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET_FILE`: Set in `connectors/.env` → `secrets/google_oauth_client_secret.txt`; Docker-compose maps this to `/run/secrets/google_oauth_client_secret`
- `CONNECTOR_GOOGLE_AUTH_MODE`: Set in `connectors/.env` (`oauth` or `service_account`)
- Client secret stored in `secrets/google_oauth_client_secret.txt`
- OAuth tokens stored in PostgreSQL (`connectors.oauth_tokens` table)

**Google Drive** (connectors/.env):
- `CONNECTOR_GOOGLE_DRIVE_FOLDER_ID`: Optional folder ID to sync

**Google Calendar** (connectors/.env):
- `CONNECTOR_GOOGLE_CALENDAR_ID`: Calendar ID (default: primary)


## Best Practices

1. **Incremental Sync**: Always use sync tokens/timestamps to avoid reprocessing
2. **Content Hashing**: Use `SyncManifest` to detect changes
3. **Error Handling**: Catch and log errors, don't fail silently
4. **Pagination**: Handle large datasets with proper pagination
5. **Rate Limiting**: Respect API rate limits
6. **Logging**: Use structured logging with appropriate levels
7. **State Management**: Save state frequently for resumability
8. **Documentation**: Provide clear setup and troubleshooting guides

## Troubleshooting

### Database Connection Issues

Check `CONNECTOR_DATABASE_URL` is correct and database is accessible.

### Index Endpoint Issues

Verify `CONNECTOR_INDEX_ENDPOINT` points to running FinAgentX API.

### Authentication Failures

See individual connector READMEs for authentication troubleshooting.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    External Services                         │
│  (Google Drive, Calendar, SAP, OneDrive, etc.)              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ API Calls
                     │
┌────────────────────▼────────────────────────────────────────┐
│                  Connector Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Google Drive │  │ Google Cal   │  │ Future       │      │
│  │ Connector    │  │ Connector    │  │ Connectors   │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                  │                  │              │
│         └──────────────────┴──────────────────┘              │
│                            │                                 │
│                   ┌────────▼────────┐                        │
│                   │  BaseConnector  │                        │
│                   │  - State Mgmt   │                        │
│                   │  - Deduplication│                        │
│                   │  - Indexing     │                        │
│                   └────────┬────────┘                        │
└────────────────────────────┼────────────────────────────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
    ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
    │ PostgreSQL  │  │ FinAgentX   │  │ OAuth2      │
    │ (connectors │  │ API         │  │ (Keycloak)  │
    │  schema)    │  │ (indexing)  │  │ (optional)  │
    └─────────────┘  └─────────────┘  └─────────────┘
```
