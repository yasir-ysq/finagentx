# Google Calendar Connector

Sync calendar events from Google Calendar to FinAgentX for indexing and search.

## Features

- **Incremental Sync**: Only processes new or modified events since last sync
- **Content Deduplication**: SHA-256 hashing to avoid reprocessing unchanged events
- **Flexible Authentication**: Supports both OAuth 2.0 (user) and Service Account authentication
- **Time Range Sync**: Configurable sync window (past and future events)
- **Rich Event Data**: Captures attendees, location, description, and metadata
- **Token Persistence**: OAuth tokens stored in database for production use

## Authentication Methods

### 1. OAuth 2.0 (User Authentication)

**Recommended for personal data indexing** - OAuth 2.0 with browser login provides true user identity and seamless access to user data without manual sharing.

When users authenticate through the browser, they grant consent to access their own Google Calendar naturally, eliminating the need to share calendars with service accounts. This approach maintains proper user identity and privacy.

#### Setup

1. Create OAuth 2.0 credentials in [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Enable Google Calendar API in APIs & Services → Library
3. Download the client configuration or note the Client ID and Secret
4. Set environment variables:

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
# From repo root
make connector-google-oauth-setup email=your-email@example.com
```

This will:
- Open your browser for Google sign-in
- Save tokens to PostgreSQL database (`connectors.oauth_tokens` table)
- Tokens can then be used by the connector running in Docker

#### Usage

```bash
# From repo root
docker compose --profile connector run --rm connector python -m connectors calendar list-calendars --oauth --user-email your-email@example.com

# Optional (from connectors/ directory)
make list-calendars email=your-email@example.com

# Sync events from primary calendar (from repo root, preferred)
make connector-sync-calendar email=your-email@example.com

# Sync events from specific calendar
docker compose --profile connector run --rm connector python -m connectors calendar sync --oauth --user-email your-email@example.com --calendar-id your-email@gmail.com
```

### 2. Service Account (Application Authentication)

> **⚠️ Important Notice: Service Account Limitations**
>
> Service accounts are provided as an integration option primarily for **testing and development purposes only**. They should **NOT** be used for production personal data indexing due to fundamental architectural limitations:
>
> **1. Manual Sharing Required**: You must manually share your calendar events with the service account email address. This defeats the purpose of automated personal data access.
>
> **2. System vs User Identity**: Service accounts represent a **system identity** (created in Google Cloud Console), not a **user identity**. This violates the personal data model where users should access their own data naturally.
>
> **3. Privacy Concerns**: Using service accounts for personal data creates security and privacy issues, as it requires sharing personal information with a system account rather than using user authentication.
>
> **✅ OAuth 2.0 Solution**: OAuth 2.0 authentication with browser login provides **true user identity** and **automatic access** to all user data without manual sharing. When users authenticate through the browser, they grant consent to access their own account naturally, eliminating the need to share calendars with service accounts.
>
> **Recommendation**: For production use with personal data, OAuth 2.0 user authentication should be used instead of service accounts.

Best for server-to-server integration where you control the calendar content.

#### Setup

1. Create a Service Account in [Google Cloud Console](https://console.cloud.google.com/iam-admin/serviceaccounts)
2. Enable Google Calendar API in APIs & Services → Library
3. Download the JSON key file
4. Share your Google Calendar with the service account email
5. Set environment variable:

```bash
export CONNECTOR_GOOGLE_CREDENTIALS_PATH="/path/to/service-account-key.json"
```

#### Usage

```bash
# From repo root
docker compose --profile connector run --rm connector python -m connectors calendar list-calendars --credentials /path/to/key.json

# From connectors/ directory
make list-calendars c=/path/to/key.json

# Sync events
docker compose --profile connector run --rm connector python -m connectors calendar sync --credentials /path/to/key.json

# Sync specific calendar
docker compose --profile connector run --rm connector python -m connectors calendar sync --credentials /path/to/key.json --calendar-id your-email@gmail.com
```

## Configuration

Set these in your `.env` file or environment:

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

# Optional: Calendar ID to sync (defaults to "primary")
CONNECTOR_GOOGLE_CALENDAR_ID=primary
# Or use a specific calendar ID like: your-email@gmail.com

# Optional: OAuth2 for FinAgentX API calls
CONNECTOR_OAUTH2_ENABLED=false
CONNECTOR_OAUTH2_CLIENT_ID=finagentx-api
CONNECTOR_OAUTH2_CLIENT_SECRET=your_secret
```

## Makefile Commands

From repo root (preferred):

```bash
# Sync calendar events (uses OAuth tokens from database)
make connector-sync-calendar email=your-email@example.com
```

From the `connectors/` directory:

```bash
# List calendars (uses OAuth tokens from database)
make list-calendars

# Sync calendar events (uses OAuth tokens from database)
make sync-calendar
```

## How It Works

### Sync Process

1. **Authentication**: Establishes connection using OAuth or Service Account
2. **Time Window**: Determines sync window (default: 30 days past, 30 days future)
3. **Fetch Events**: Retrieves events from specified calendar within time window
4. **Content Hashing**: Computes SHA-256 hash of event data
5. **Change Detection**: Compares with stored hashes to detect changes
6. **Format Event**: Converts event to searchable text format
7. **Indexing**: Sends event content to FinAgentX API for FAISS indexing
8. **State Update**: Saves last sync timestamp for next incremental sync

### Event Data Captured

Each synced event includes:

- **Basic Info**: Title, description, status, visibility
- **Time**: Start time, end time, all-day flag
- **Location**: Event location/venue
- **People**: Creator, organizer, attendees with response status
- **Metadata**: Created date, updated date, event URL
- **Timestamps**: When event was created and last modified

### State Management

The connector maintains state in the `connectors.connector_state` table:

- `last_sync`: ISO timestamp of last successful sync
- `events_synced`: Number of events processed in last sync

### Content Deduplication

Event hashes are stored in `connectors.sync_manifest` table:

- `content_id`: `calendar:{event_id}`
- `content_hash`: SHA-256 hash of formatted event text
- `metadata`: Event metadata (title, times, attendees, etc.)

## Event Text Format

Events are formatted as searchable text:

```
Title: Team Standup
Description: Daily sync meeting
Start: 2024-01-15T09:00:00-05:00
End: 2024-01-15T09:30:00-05:00
Location: Conference Room A
Attendees:
  - John Doe (john@example.com) - accepted
  - Jane Smith (jane@example.com) - tentative
Creator: John Doe (john@example.com)
Organizer: John Doe (john@example.com)
Status: confirmed
Visibility: default
```

## Sync Window

The connector uses a **rolling time window** relative to the moment the sync runs.

### First sync
On the very first run (no prior sync state stored), the window is:
- **Start (`timeMin`)**: 30 days before the current date/time
- **End (`timeMax`)**: 30 days after the current date/time

For example, if you run `make connector-sync-calendar` on June 9 2026, events from **May 10 2026** through **July 9 2026** will be fetched.

> **Note:** Events outside this 30-day past window will **not** be retrieved on the first sync.
>
> **To backfill older events**, manually set `last_sync` to your desired start date in the database, then re-run the sync. Because `last_sync` is set, the connector will use it as `timeMin` instead of the 30-day default:
>
> ```sql
> -- Replace '2026-01-01T00:00:00' with your desired start date
> INSERT INTO connectors.connector_state (connector_name, key, value, updated_at)
> VALUES ('GoogleCalendarConnector', 'last_sync', '2026-01-01T00:00:00', NOW())
> ON CONFLICT (connector_name, key) DO UPDATE SET value = EXCLUDED.value, updated_at = NOW();
> ```
>
> To reset back to the 30-day default (e.g. start fresh), delete the row instead:
>
> ```sql
> DELETE FROM connectors.connector_state
> WHERE connector_name = 'GoogleCalendarConnector' AND key = 'last_sync';
> ```

### Subsequent syncs
After the first sync, the connector stores the timestamp of the last successful sync in `ConnectorState`. On the next run:
- **Start (`timeMin`)**: the stored `last_sync` timestamp (incremental — only new/updated events are fetched)
- **End (`timeMax`)**: 30 days after the current date/time

This means subsequent syncs are incremental and will not re-process already-seen events.

## Troubleshooting

### OAuth Issues

**Problem**: "OAuth authentication failed"

**Solutions**:
- Ensure Client ID and Secret are correct
- Check that OAuth consent screen is configured
- Verify redirect URI includes `http://localhost`
- Ensure `--user-email` parameter is provided

### Service Account Issues

**Problem**: "No calendars found"

**Solution**: Service accounts can only see calendars explicitly shared with them:
1. Find your service account email in the JSON key file
2. Share your Google Calendar with that email address
3. Grant "See all event details" permission

### Permission Errors

**Problem**: "Insufficient permissions"

**Solution**: Ensure the OAuth scope or Service Account has `calendar.readonly` permission enabled in Google Cloud Console.

### Events not syncing

**Solution**:
- Check that events fall within the sync window (30 days past/future)
- Verify the calendar ID is correct (use `list-calendars` command)
- Check connector logs for API errors

## Architecture

The Google Calendar connector follows the standard connector pattern:

- **Extends**: `BaseConnector` from `connectors.base`
- **Uses**: `ConnectorState` for sync timestamps
- **Uses**: `SyncManifest` for content deduplication
- **Calls**: `index_content()` to upload to FinAgentX

See the main [Connectors README](../README.md) for integration patterns and architecture details.
