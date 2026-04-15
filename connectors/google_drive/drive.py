"""Google Drive connector."""

from __future__ import annotations

import io
import logging
import os
from datetime import datetime
from typing import Any

from google.auth import default
from google.oauth2.credentials import Credentials as OAuthCredentials
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload

from base import BaseConnector

logger = logging.getLogger(__name__)

# OAuth scopes for Google Drive
DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


class GoogleDriveConnector(BaseConnector):
    """Connector for Google Drive."""

    def __init__(self, user_email: str | None = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_email = user_email
        self.service = None
        self._setup_credentials()

    def _setup_credentials(self) -> None:
        """Setup Google API credentials based on auth mode."""
        credentials = None
        auth_mode = getattr(self.config, "google_auth_mode", "service_account")

        if auth_mode == "oauth":
            credentials = self._setup_oauth_credentials()
            if not credentials:
                raise RuntimeError(
                    "OAuth authentication failed. Check CONNECTOR_GOOGLE_OAUTH_CLIENT_ID and CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET."
                )
        else:
            credentials = self._setup_service_account_credentials()
            if not credentials:
                raise RuntimeError(
                    "Service account authentication failed. Check CONNECTOR_GOOGLE_CREDENTIALS_PATH or configure Application Default Credentials."
                )

        # Build the Drive API service
        self.service = build("drive", "v3", credentials=credentials)

    def _setup_service_account_credentials(self) -> ServiceAccountCredentials | None:
        """Setup credentials using service account JSON file."""
        if self.config.google_credentials_path and os.path.exists(self.config.google_credentials_path):
            logger.info("Using service account credentials")
            return ServiceAccountCredentials.from_service_account_file(
                self.config.google_credentials_path,
                scopes=DRIVE_SCOPES,
            )

        # Fallback to Application Default Credentials (ADC)
        try:
            credentials, _ = default(scopes=DRIVE_SCOPES)
            logger.info("Using Application Default Credentials")
            return credentials
        except Exception as e:
            logger.warning(f"Could not use default credentials: {e}")
            return None

    def _setup_oauth_credentials(self) -> OAuthCredentials | None:
        """Setup credentials using OAuth user consent flow."""
        # Load existing tokens from database
        tokens = self._load_oauth_tokens_from_db()
        if tokens:
            logger.info("Loading existing OAuth tokens from database")
            credentials = OAuthCredentials.from_authorized_user_info(tokens, DRIVE_SCOPES)
            # Refresh if expired
            if credentials and credentials.expired and credentials.refresh_token:
                from google.auth.transport.requests import Request

                credentials.refresh(Request())
                self._save_oauth_tokens_to_db(credentials)
            return credentials

        # No existing tokens found
        logger.error(
            f"No OAuth tokens found in database for user {self.user_email}. "
            "Run 'python scripts/google_oauth_setup.py --user-email <email> --provider google_drive' to set up OAuth tokens."
        )
        return None

    def _load_oauth_tokens_from_db(self) -> dict | None:
        """Load OAuth tokens from database."""
        if not self.user_email:
            logger.warning("No user_email provided, cannot load OAuth tokens from database")
            return None

        try:
            from db.models import OAuthToken
            from db.session import get_db_session

            with get_db_session() as session:
                token_record = (
                    session.query(OAuthToken)
                    .filter(
                        OAuthToken.provider == "google_drive",
                        OAuthToken.user_email == self.user_email,
                    )
                    .first()
                )

                if token_record:
                    return {
                        "token": token_record.access_token,
                        "refresh_token": token_record.refresh_token,
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "client_id": token_record.client_id,
                        "client_secret": token_record.client_secret,
                        "scopes": token_record.scopes.split(",") if token_record.scopes else [],
                    }
        except Exception as e:
            logger.warning(f"Could not load tokens from database: {e}")

        return None

    def _save_oauth_tokens_to_db(self, credentials: OAuthCredentials) -> None:
        """Save OAuth tokens to database."""
        if not self.user_email:
            logger.warning("No user_email provided, cannot save OAuth tokens to database")
            return

        try:
            from db.models import OAuthToken
            from db.session import get_db_session

            with get_db_session() as session:
                # Check if token exists
                token_record = (
                    session.query(OAuthToken)
                    .filter(
                        OAuthToken.provider == "google_drive",
                        OAuthToken.user_email == self.user_email,
                    )
                    .first()
                )

                token_data = {
                    "access_token": credentials.token,
                    "refresh_token": credentials.refresh_token,
                    "client_id": credentials.client_id,
                    "client_secret": credentials.client_secret,
                    "scopes": ",".join(credentials.scopes) if credentials.scopes else "",
                    "expires_at": datetime.fromtimestamp(credentials.expiry.timestamp())
                    if credentials.expiry
                    else None,
                    "updated_at": datetime.utcnow(),
                }

                if token_record:
                    # Update existing
                    for key, value in token_data.items():
                        setattr(token_record, key, value)
                else:
                    # Create new
                    token_record = OAuthToken(provider="google_drive", user_email=self.user_email, **token_data)
                    session.add(token_record)

                session.commit()
                logger.info("OAuth tokens saved to database")

        except Exception as e:
            logger.error(f"Failed to save tokens to database: {e}")

    def sync(self) -> None:
        """Sync files from Google Drive."""
        logger.info("Starting Google Drive sync...")

        try:
            # Get the sync token/state
            sync_token = self.state.get_state("sync_token")

            # List files in the specified folder or root
            folder_id = self.config.google_drive_folder_id or "root"

            page_token = sync_token if sync_token and sync_token != "complete" else None
            files_listed = 0
            files_indexed = 0
            files_skipped = 0
            files_failed = 0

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
                    files_listed += 1
                    result = self._process_file(file)
                    if result is True:
                        files_indexed += 1
                    elif result is False:
                        files_failed += 1
                    else:  # None — skipped
                        files_skipped += 1

                page_token = results.get("nextPageToken")
                if not page_token:
                    break

            # Update sync state
            self.state.set_state("sync_token", page_token or "complete")
            self.state.set_state("last_sync", str(files_indexed))

            logger.info(
                "Google Drive sync completed. "
                f"Listed={files_listed}  Indexed={files_indexed}  "
                f"Skipped={files_skipped}  Failed={files_failed}"
            )

            if files_failed:
                logger.warning(f"{files_failed} file(s) failed to index — re-run sync to retry.")

        except HttpError as e:
            logger.error(f"Google Drive API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error during Google Drive sync: {e}")
            raise

    # Google Workspace types that can be exported → target MIME type
    _EXPORT_MIME_TYPES: dict[str, str] = {
        "application/vnd.google-apps.document": "text/plain",
        "application/vnd.google-apps.spreadsheet": "text/csv",
    }

    # MIME type → file extension (used to add missing extensions)
    _MIME_TO_EXT: dict[str, str] = {
        "text/plain": ".txt",
        "text/csv": ".csv",
        "text/markdown": ".md",
        "text/html": ".html",
        "application/pdf": ".pdf",
        "application/msword": ".doc",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
        "application/vnd.ms-excel": ".xls",
    }

    # Regular (binary/text) MIME types that are worth indexing
    _INDEXABLE_MIME_TYPES: frozenset[str] = frozenset(
        {
            "application/pdf",
            "text/plain",
            "text/markdown",
            "text/html",
            "text/csv",
            "application/msword",  # .doc
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # .docx
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
            "application/vnd.ms-excel",  # .xls
        }
    )

    def _process_file(self, file: dict[str, Any]) -> bool | None:
        """Process a single file from Google Drive.

        Returns
        -------
        True  – file was successfully indexed
        False – file should have been indexed but an error occurred
        None  – file was skipped (unsupported type or unchanged content)
        """
        file_id = file["id"]
        file_name = file["name"]
        mime_type = file["mimeType"]

        # Google Workspace files: export supported types, skip the rest
        if mime_type.startswith("application/vnd.google-apps"):
            export_mime = self._EXPORT_MIME_TYPES.get(mime_type)
            if export_mime is None:
                logger.debug(f"Skipping Google Workspace type '{mime_type}': {file_name}")
                return None
        else:
            export_mime = None
            # Regular files: only index allowlisted MIME types
            if mime_type not in self._INDEXABLE_MIME_TYPES:
                logger.debug(f"Skipping non-indexable type '{mime_type}': {file_name}")
                return None

        # Download or export file content
        try:
            file_content = io.BytesIO()
            if export_mime:
                request = self.service.files().export_media(fileId=file_id, mimeType=export_mime)
                mime_type = export_mime
            else:
                request = self.service.files().get_media(fileId=file_id)

            downloader = MediaIoBaseDownload(file_content, request)
            done = False

            while done is False:
                status, done = downloader.next_chunk()

            content_bytes = file_content.getvalue()

            # Ensure filename has an extension (Google Workspace exports lack one)
            if not os.path.splitext(file_name)[1]:
                ext = self._MIME_TO_EXT.get(mime_type, "")
                if ext:
                    file_name = f"{file_name}{ext}"

            # Check if content has changed (read-only check)
            content_id = f"drive:{file_id}"
            if not self.manifest.is_content_changed(content_id, content_bytes):
                logger.debug(f"File unchanged: {file_name}")
                return None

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

            # Index the content — raises on failure
            self.index_content(content_bytes, metadata)

            # Only update manifest hash after successful indexing
            self.manifest.update_content_hash(content_id, content_bytes, metadata)
            logger.info(f"Indexed file: {file_name}")
            return True

        except Exception as e:
            logger.error(f"Error processing file {file_name}: {e}")
            return False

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
