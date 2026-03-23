# Adding a New Connector

This guide shows how to add a new connector (e.g., SAP, OneDrive, Salesforce) to the FinAgentX connectors package.

## Step 1: Create Vendor Package

Create a new directory under `src/connectors/` for your vendor:

```bash
mkdir -p src/connectors/sap
touch src/connectors/sap/__init__.py
```

## Step 2: Implement Connector Class

Create your connector file (e.g., `src/connectors/sap/finance.py`):

```python
"""SAP Finance connector."""

from __future__ import annotations

import logging
from typing import Any

from ..base import BaseConnector

logger = logging.getLogger(__name__)


class SAPFinanceConnector(BaseConnector):
    """Connector for SAP Finance data."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Initialize SAP client/credentials here
        self._setup_sap_client()

    def _setup_sap_client(self) -> None:
        """Setup SAP API client."""
        # TODO: Initialize SAP connection
        # Use self.config for configuration values
        pass

    def sync(self) -> None:
        """Sync data from SAP Finance."""
        logger.info("Starting SAP Finance sync...")

        try:
            # Get last sync state
            sync_token = self.state.get_state("sync_token")

            # Fetch data from SAP
            records = self._fetch_sap_records(sync_token)

            records_processed = 0
            for record in records:
                self._process_record(record)
                records_processed += 1

            # Update sync state
            self.state.set_state("last_sync", "complete")
            self.state.set_state("records_synced", str(records_processed))

            logger.info(f"SAP Finance sync completed. Processed {records_processed} records.")

        except Exception as e:
            logger.error(f"Error during SAP Finance sync: {e}")
            raise

    def _fetch_sap_records(self, sync_token: str | None) -> list[dict[str, Any]]:
        """Fetch records from SAP."""
        # TODO: Implement SAP API calls
        return []

    def _process_record(self, record: dict[str, Any]) -> None:
        """Process a single SAP record."""
        record_id = record['id']

        # Create text representation
        record_text = self._format_record(record)

        # Check if content has changed
        content_id = f"sap_finance:{record_id}"
        if not self.manifest.is_content_changed(content_id, record_text):
            logger.debug(f"Record unchanged: {record_id}")
            return

        # Prepare metadata
        metadata = {
            "source": "sap_finance",
            "record_id": record_id,
            "title": record.get('title', 'Unknown'),
            # Add more SAP-specific metadata
        }

        # Index the content
        self.index_content(record_text, metadata)
        logger.info(f"Indexed record: {record_id}")

    def _format_record(self, record: dict[str, Any]) -> str:
        """Format SAP record as text for indexing."""
        # TODO: Format record data
        return str(record)
```

## Step 3: Add Configuration

Update `src/connectors/config.py` to add SAP-specific settings:

```python
# SAP settings
sap_api_url: str = Field(
    default="",
    description="SAP API endpoint URL",
)
sap_client_id: str = Field(
    default="",
    description="SAP client ID",
)
sap_client_secret: str = Field(
    default="",
    description="SAP client secret",
)
```

## Step 4: Add CLI Commands

Update `src/connectors/cli.py` to add SAP commands:

```python
from .sap.finance import SAPFinanceConnector

@cli.group()
def sap() -> None:
    """SAP commands."""
    pass

@sap.command()
def sync() -> None:
    """Sync data from SAP Finance."""
    config = ConnectorConfig.from_env()

    try:
        connector = SAPFinanceConnector(config)
        connector.sync()
        connector.close()
        console.print("✅ SAP Finance sync completed", style="green")
    except Exception as e:
        console.print(f"❌ Sync failed: {e}", style="red")
        sys.exit(1)
```

## Step 5: Update Dependencies

If your connector needs additional packages, add them to `pyproject.toml`:

```toml
dependencies = [
    # ... existing dependencies ...
    "sap-sdk>=1.0.0",  # Example SAP package
]
```

## Step 6: Add Makefile Targets

Add convenience targets to `Makefile`:

```makefile
sync-sap:
	@echo "Syncing SAP Finance..."
	cd src/connectors && python -m connectors sap sync
```

## Step 7: Update Documentation

Add your connector to the README.md usage section.

## Key Points

- **Extend `BaseConnector`**: All connectors inherit from this base class
- **Implement `sync()`**: This is the main method that performs the sync
- **Use `ConnectorState`**: For storing sync tokens and incremental sync state
- **Use `SyncManifest`**: For content deduplication via SHA-256 hashing
- **Call `index_content()`**: To upload content to FinAgentX FAISS index
- **No dependencies on main app**: Only use modules within the connectors package
- **Configuration via env vars**: Use `CONNECTOR_` prefix for all settings
