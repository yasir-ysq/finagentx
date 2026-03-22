"""Google Drive connector."""

from __future__ import annotations

import logging
import os
from typing import Any

from google.auth import default
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload

from ..base import BaseConnector

logger = logging.getLogger(__name__)


class GoogleDriveConnector(BaseConnector):
    """Connector for Google Drive."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.service = None
        self._setup_credentials()

    def _setup_credentials(self) -> None:
        """Setup Google API credentials."""
        credentials = None

        # Try service account first
        if self.config.google_credentials_path and os.path.exists(
            self.config.google_credentials_path
        ):
            credentials = ServiceAccountCredentials.from_service_account_file(
                self.config.google_credentials_path,
                scopes=["https://www.googleapis.com/auth/drive.readonly"],
            )
        else:
            # Try default credentials (ADC)
            try:
                credentials, _ = default(
                    scopes=["https://www.googleapis.com/auth/drive.readonly"]
                )
            except Exception as e:
                logger.warning(f"Could not use default credentials: {e}")

        if not credentials:
            raise RuntimeError(
                "No valid Google credentials found. Set GOOGLE_CREDENTIALS_PATH or configure ADC."
            )

        # Build the Drive API service
        self.service = build("drive", "v3", credentials=credentials)

    def sync(self) -> None:
        """Sync files from Google Drive."""
        logger.info("Starting Google Drive sync...")

        try:
            # Get the sync token/state
            sync_token = self.state.get_state("sync_token")

            # List files in the specified folder or root
            folder_id = self.config.google_drive_folder_id or "root"

            page_token = sync_token if sync_token and sync_token != "complete" else None
            files_processed = 0

            while True:
                query = f"'{folder_id}' in parents and trashed=false"

                results = (
                    self.service.files()
                    .list(
                        q=query,
                        fields="nextPageToken, files(id, name, mimeType, size, modifiedTime, parents)",
                        pageToken=page_token,
                        pageSize=1000,
                    )
                    .execute()
                )

                files = results.get("files", [])

                for file in files:
                    self._process_file(file)
                    files_processed += 1

                page_token = results.get("nextPageToken")
                if not page_token:
                    break

            # Update sync state
            self.state.set_state("sync_token", page_token or "complete")
            self.state.set_state("last_sync", str(files_processed))

            logger.info(
                f"Google Drive sync completed. Processed {files_processed} files."
            )

        except HttpError as e:
            logger.error(f"Google Drive API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error during Google Drive sync: {e}")
            raise

    def _process_file(self, file: dict[str, Any]) -> None:
        """Process a single file from Google Drive."""
        file_id = file["id"]
        file_name = file["name"]
        mime_type = file["mimeType"]

        # Skip Google Workspace files for now (they need export)
        if mime_type.startswith("application/vnd.google-apps"):
            logger.info(f"Skipping Google Workspace file: {file_name}")
            return

        # Download file content
        try:
            request = self.service.files().get_media(fileId=file_id)

            # Download to memory
            import io

            file_content = io.BytesIO()
            downloader = MediaIoBaseDownload(file_content, request)
            done = False

            while done is False:
                status, done = downloader.next_chunk()

            content_bytes = file_content.getvalue()

            # Check if content has changed
            content_id = f"drive:{file_id}"
            if not self.manifest.is_content_changed(content_id, content_bytes):
                logger.debug(f"File unchanged: {file_name}")
                return

            # Prepare metadata
            metadata = {
                "source": "google_drive",
                "file_id": file_id,
                "title": file_name,
                "mime_type": mime_type,
                "size": file.get("size"),
                "modified_time": file.get("modifiedTime"),
                "parents": file.get("parents", []),
                "url": f"https://drive.google.com/file/d/{file_id}/view",
            }

            # Index the content
            self.index_content(content_bytes, metadata)
            logger.info(f"Indexed file: {file_name}")

        except Exception as e:
            logger.error(f"Error processing file {file_name}: {e}")

    def list_folders(self) -> list[dict[str, Any]]:
        """List all folders in Drive."""
        try:
            results = (
                self.service.files()
                .list(
                    q="mimeType='application/vnd.google-apps.folder' and trashed=false",
                    fields="files(id, name, parents)",
                    pageSize=1000,
                )
                .execute()
            )

            return results.get("files", [])

        except HttpError as e:
            logger.error(f"Error listing folders: {e}")
            return []
