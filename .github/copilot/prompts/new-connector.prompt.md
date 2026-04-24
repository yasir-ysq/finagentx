---
description: Add a new external connector (e.g., Slack, OneDrive, Salesforce) to the connectors package
mode: agent
---

# New Connector

Use this prompt when you need to integrate a new external service into FinAgentX.

## Steps

1. **Ask the user** for:
   - Vendor name (e.g., `slack`, `onedrive`, `salesforce`)
   - Data source description (what data will be synced)
   - Authentication method (API key, OAuth, service account)
   - Any vendor-specific Python packages needed

2. **Create the vendor package** under `connectors/<vendor>/`:
   ```
   connectors/<vendor>/__init__.py
   connectors/<vendor>/<source>.py
   ```

3. **Implement the connector class** in `connectors/<vendor>/<source>.py`:
   - Extend `BaseConnector` from `connectors/base.py`
   - Implement `sync()` method
   - Use `self.state` (`ConnectorState`) for sync tokens / incremental sync
   - Use `self.manifest` (`SyncManifest`) for SHA-256 content deduplication
   - Call `self.index_content(content, metadata)` to push to the API
   - Use `logging.getLogger(__name__)` for logging
   - Refer to `connectors/google_drive/drive.py` as a working example

4. **Add configuration** to `connectors/config.py`:
   - Add vendor-specific fields to `ConnectorConfig`
   - Use `CONNECTOR_` prefix convention
   - For secrets, add a `*_file` field and resolve in `_resolve_file_secrets`
   - Use `AliasChoices` for `CONNECTOR_*` → unprefixed fallback

5. **Add CLI commands** in `connectors/cli.py`:
   - Add a `@cli.group()` for the vendor
   - Add `sync`, `list-*`, and any other relevant subcommands
   - Follow the pattern of the existing `drive` and `calendar` groups

6. **Update environment files**:
   - Add new env vars to `connectors/.env.example`
   - Add any new secrets to `secrets.example/`
   - If Docker needs new secret mounts, update `docker-compose.yml` connector service

7. **Add Makefile targets**:
   - Add `sync-<vendor>` and other targets to `connectors/Makefile`
   - Add wrapper targets to root `Makefile` (e.g., `connector-sync-<vendor>`)

8. **Add dependencies** to `connectors/pyproject.toml` if new packages are needed.
   Tell the user to run: `cd connectors && uv sync`

9. **Write tests** in `connectors/tests/test_<vendor>.py`.

10. **Verify** by telling the user to run:
    ```bash
    make -C connectors lint
    make -C connectors build
    ```
