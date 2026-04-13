"""Google Drive connector."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Any

from google.auth import default
from google.oauth2.credentials import Credentials as OAuthCredentials
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from google_auth_oauthlib.flow import InstalledAppFlow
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
        # Try to load existing tokens from database first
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

        # Fallback to file (for development)
        tokens_path = self.config.google_oauth_tokens_path or "google_oauth_tokens.json"
        if os.path.exists(tokens_path):
            logger.info("Loading existing OAuth tokens from file")
            credentials = OAuthCredentials.from_authorized_user_file(tokens_path, DRIVE_SCOPES)
            # Refresh if expired and save to database
            if credentials and credentials.expired and credentials.refresh_token:
                from google.auth.transport.requests import Request

                credentials.refresh(Request())
                self._save_oauth_tokens_to_db(credentials)
            return credentials

        # No existing tokens - need to run OAuth flow
        logger.info("No OAuth tokens found, initiating OAuth flow")
        return self._run_oauth_flow()

    def _run_oauth_flow(self) -> OAuthCredentials | None:
        """Run the OAuth consent flow to get user credentials."""
        # Check for OAuth client credentials
        client_id = self.config.google_oauth_client_id
        client_secret = self.config.google_oauth_client_secret

        if not client_id or not client_secret:
            logger.error(
                "OAuth mode requires CONNECTOR_GOOGLE_OAUTH_CLIENT_ID and "
                "CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET to be set"
            )
            return None

        logger.info(f"Using OAuth Client ID: {client_id[:20]}...")
        logger.info(f"OAuth Client Secret configured: {'Yes' if client_secret else 'No'}")

        # Build client config for OAuth flow
        client_config = {
            "installed": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [self.config.oauth_callback_url or "http://localhost:8080"],
            }
        }

        try:
            flow = InstalledAppFlow.from_client_config(client_config, DRIVE_SCOPES)
            # Use a specific port that matches our Docker port mapping
            credentials = flow.run_local_server(port=8080, bind_addr="0.0.0.0")

            # Save tokens for future use
            tokens_path = self.config.google_oauth_tokens_path or "google_oauth_tokens.json"
            self._save_oauth_tokens(credentials, tokens_path)
            logger.info(f"OAuth tokens saved to {tokens_path}")

            return credentials
        except Exception as e:
            logger.error(f"OAuth flow failed: {e}")
            return None

    def _save_oauth_tokens(self, credentials: OAuthCredentials, tokens_path: str) -> None:
        """Save OAuth tokens to file."""
        with open(tokens_path, "w") as f:
            json.dump(
                {
                    "token": credentials.token,
                    "refresh_token": credentials.refresh_token,
                    "token_uri": credentials.token_uri,
                    "client_id": credentials.client_id,
                    "client_secret": credentials.client_secret,
                    "scopes": credentials.scopes,
                },
                f,
            )

        # Also save to database for production
        self._save_oauth_tokens_to_db(credentials)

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

            logger.info(f"Google Drive sync completed. Processed {files_processed} files.")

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
