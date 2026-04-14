# Google Drive Connector

Sync files and folders from Google Drive to FinAgentX for indexing and search.

## Features

- **Incremental Sync**: Only processes new or modified files using sync tokens
- **Content Deduplication**: SHA-256 hashing to avoid reprocessing unchanged content
- **Flexible Authentication**: Supports both OAuth 2.0 (user) and Service Account authentication
- **Folder-based Sync**: Sync specific folders or entire Drive
- **Token Persistence**: OAuth tokens stored in database for production use

## Authentication Methods

### 1. OAuth 2.0 (User Authentication)

**Recommended for personal data indexing** - OAuth 2.0 with browser login provides true user identity and seamless access to user data without manual sharing.

When users authenticate through the browser, they grant consent to access their own Google Drive naturally, eliminating the need to share files with service accounts. This approach maintains proper user identity and privacy.

#### Setup

1. Create OAuth 2.0 credentials in [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Download the client configuration or note the Client ID and Secret
3. Set environment variables:

```bash
# In connectors/.env file
CONNECTOR_GOOGLE_OAUTH_CLIENT_ID="your_client_id"

# In secrets/google_oauth_client_secret.txt (Docker secrets pattern)
your_client_secret
```

#### First-time Authentication

**Important:** OAuth authentication must be done locally (outside Docker) because the browser cannot open inside a container.

See the [Google OAuth Setup](../README.md#google-oauth-setup) section in the main README for detailed instructions.

**Quick start:**

```bash
# Navigate to connectors directory
cd connectors

# Dependencies are managed by uv (see pyproject.toml)
# Google libraries are already declared in dependencies
uv sync

# Run OAuth setup locally (opens browser)
make google-oauth-setup email=your-email@example.com
```

This will:
- Open your browser for Google sign-in
- Save tokens to PostgreSQL database (`connectors.oauth_tokens` table)
- Tokens can then be used by the connector running in Docker

#### Usage

```bash
# From repo root
docker compose --profile connector run --rm connector python -m connectors drive list-files --oauth --user-email your-email@example.com

# From connectors/ directory
make list-drive-files user-email=your-email@example.com

# Sync files
docker compose --profile connector run --rm connector python -m connectors drive sync --oauth --user-email your-email@example.com

# Sync specific folder
docker compose --profile connector run --rm connector python -m connectors drive sync --oauth --user-email your-email@example.com --folder-id YOUR_FOLDER_ID
```

### 2. Service Account (Application Authentication)

> **⚠️ Important Notice: Service Account Limitations**
>
> Service accounts are provided as an integration option primarily for **testing and development purposes only**. They should **NOT** be used for production personal data indexing due to fundamental architectural limitations:
>
> **1. Manual Sharing Required**: You must manually share your Google Drive files and folders with the service account email address. This defeats the purpose of automated personal data access.
>
> **2. System vs User Identity**: Service accounts represent a **system identity** (created in Google Cloud Console), not a **user identity**. This violates the personal data model where users should access their own data naturally.
>
> **3. Privacy Concerns**: Using service accounts for personal data creates security and privacy issues, as it requires sharing personal information with a system account rather than using user authentication.
>
> **✅ OAuth 2.0 Solution**: OAuth 2.0 authentication with browser login provides **true user identity** and **automatic access** to all user data without manual sharing. When users authenticate through the browser, they grant consent to access their own account naturally, eliminating the need to share files with service accounts.
>
> **Recommendation**: For production use with personal data, OAuth 2.0 user authentication should be used instead of service accounts.

Best for server-to-server integration where you control the Drive content.

#### Setup

1. Create a Service Account in [Google Cloud Console](https://console.cloud.google.com/iam-admin/serviceaccounts)
2. Download the JSON key file
3. Share your Google Drive folders with the service account email
4. Set environment variable:

```bash
export CONNECTOR_GOOGLE_CREDENTIALS_PATH="/path/to/service-account-key.json"
```

#### Usage

```bash
# From repo root
docker compose --profile connector run --rm connector python -m connectors drive list-folders --credentials /path/to/key.json

# From connectors/ directory
make list-drive-folders c=/path/to/key.json

# Sync files
docker compose --profile connector run --rm connector python -m connectors drive sync --credentials /path/to/key.json

# Sync specific folder
docker compose --profile connector run --rm connector python -m connectors drive sync --credentials /path/to/key.json --folder-id YOUR_FOLDER_ID
```

## Configuration

Set these in your `connectors/.env` file or environment:

```bash
# Required: Database connection
CONNECTOR_DATABASE_URL=postgresql://user:pass@localhost:5432/finagentx

# Required: FinAgentX API endpoint for indexing
CONNECTOR_INDEX_ENDPOINT=http://localhost:8000

# Authentication (choose one method)
# Method 1: Service Account
CONNECTOR_GOOGLE_CREDENTIALS_PATH=/path/to/service-account.json

# Method 2: OAuth 2.0
CONNECTOR_GOOGLE_OAUTH_CLIENT_ID=your_client_id
# Client secret is read from secrets/google_oauth_client_secret.txt (Docker secrets pattern)
# For local dev: CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret
# OAuth tokens are stored in PostgreSQL database (connectors.oauth_tokens table)

# Optional: Specific folder to sync (defaults to root)
CONNECTOR_GOOGLE_DRIVE_FOLDER_ID=your_folder_id

# Optional: OAuth2 for FinAgentX API calls
CONNECTOR_OAUTH2_ENABLED=false
CONNECTOR_OAUTH2_CLIENT_ID=finagentx-api
CONNECTOR_OAUTH2_CLIENT_SECRET=your_secret
```

## Makefile Commands

From the `connectors/` directory:

```bash
# List folders (uses OAuth tokens from database)
make list-drive-folders

# Sync all files (uses OAuth tokens from database)
make sync-drive
```

## How It Works

### Sync Process

1. **Authentication**: Establishes connection using OAuth or Service Account
2. **Fetch Files**: Retrieves file list from specified folder (or root)
3. **Content Hashing**: Computes SHA-256 hash of each file
4. **Change Detection**: Compares with stored hashes to detect changes
5. **Download**: Downloads only new or modified files
6. **Indexing**: Sends content to FinAgentX API for FAISS indexing
7. **State Update**: Saves sync token for next incremental sync

### Supported File Types

- **Regular files**: PDFs, documents, images, etc. are downloaded and indexed
- **Google Workspace files**: Currently skipped (Docs, Sheets, Slides)
  - Future: Will export to appropriate format (PDF, Excel, etc.)

### State Management

The connector maintains state in the `connectors.connector_state` table:

- `sync_token`: Pagination token for incremental sync
- `last_sync`: Number of files processed in last sync

### Content Deduplication

File hashes are stored in `connectors.sync_manifest` table:

- `content_id`: `drive:{file_id}`
- `content_hash`: SHA-256 hash of file content
- `metadata`: File metadata (name, size, modified time, etc.)

## Troubleshooting

### OAuth Issues

**Problem**: "OAuth authentication failed"

**Solutions**:
- Ensure Client ID and Secret are correct
- Check that OAuth consent screen is configured
- Verify redirect URI includes `http://localhost`
- Ensure `--user-email` parameter is provided

### Service Account Issues

**Problem**: "No files found"

**Solution**: Service accounts can only see files/folders explicitly shared with them:
1. Find your service account email in the JSON key file
2. Share your Drive folder with that email address
3. Grant "Viewer" or "Editor" access

### Permission Errors

**Problem**: "Insufficient permissions"

**Solution**: Ensure the OAuth scope or Service Account has `drive.readonly` permission enabled in Google Cloud Console.

## Architecture

The Google Drive connector follows the standard connector pattern:

- **Extends**: `BaseConnector` from `connectors.base`
- **Uses**: `ConnectorState` for sync tokens
- **Uses**: `SyncManifest` for content deduplication
- **Calls**: `index_content()` to upload to FinAgentX

See the main [Connectors README](../README.md) for integration patterns and architecture details.
