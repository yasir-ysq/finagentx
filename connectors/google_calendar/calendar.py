"""Google Calendar connector."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta
from typing import Any

from google.auth import default
from google.oauth2.credentials import Credentials as OAuthCredentials
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from base import BaseConnector

logger = logging.getLogger(__name__)

# OAuth scopes for Google Calendar
CALENDAR_SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]


class GoogleCalendarConnector(BaseConnector):
    """Connector for Google Calendar."""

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

        # Build the Calendar API service
        self.service = build("calendar", "v3", credentials=credentials)

    def _setup_service_account_credentials(self) -> ServiceAccountCredentials | None:
        """Setup credentials using service account JSON file."""
        if self.config.google_credentials_path and os.path.exists(self.config.google_credentials_path):
            logger.info("Using service account credentials")
            return ServiceAccountCredentials.from_service_account_file(
                self.config.google_credentials_path,
                scopes=CALENDAR_SCOPES,
            )

        # Fallback to Application Default Credentials (ADC)
        try:
            credentials, _ = default(scopes=CALENDAR_SCOPES)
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
            credentials = OAuthCredentials.from_authorized_user_info(tokens, CALENDAR_SCOPES)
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
            credentials = OAuthCredentials.from_authorized_user_file(tokens_path, CALENDAR_SCOPES)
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
                "redirect_uris": ["http://localhost"],
            }
        }

        try:
            flow = InstalledAppFlow.from_client_config(client_config, CALENDAR_SCOPES)
            credentials = flow.run_local_server(port=0)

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
                        OAuthToken.provider == "google_calendar",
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
                        OAuthToken.provider == "google_calendar",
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
                    token_record = OAuthToken(provider="google_calendar", user_email=self.user_email, **token_data)
                    session.add(token_record)

                session.commit()
                logger.info("OAuth tokens saved to database")

        except Exception as e:
            logger.error(f"Failed to save tokens to database: {e}")

    def sync(self) -> None:
        """Sync events from Google Calendar."""
        logger.info("Starting Google Calendar sync...")

        try:
            # Get the last sync time
            last_sync_str = self.state.get_state("last_sync")
            last_sync = None

            if last_sync_str:
                try:
                    last_sync = datetime.fromisoformat(last_sync_str)
                except ValueError:
                    logger.warning(f"Invalid last_sync format: {last_sync_str}")
                    last_sync = None

            # If no previous sync, get events from the last 30 days
            if not last_sync:
                time_min = datetime.utcnow() - timedelta(days=30)
            else:
                time_min = last_sync

            time_max = datetime.utcnow() + timedelta(days=30)  # Get 30 days ahead

            # Get calendar ID
            calendar_id = self.config.google_calendar_id

            # List events
            events_processed = 0
            page_token = None

            while True:
                events_result = (
                    self.service.events()
                    .list(
                        calendarId=calendar_id,
                        timeMin=time_min.isoformat() + "Z",
                        timeMax=time_max.isoformat() + "Z",
                        singleEvents=True,
                        orderBy="startTime",
                        pageToken=page_token,
                        maxResults=250,
                    )
                    .execute()
                )

                events = events_result.get("items", [])

                for event in events:
                    self._process_event(event)
                    events_processed += 1

                page_token = events_result.get("nextPageToken")
                if not page_token:
                    break

            # Update sync state
            self.state.set_state("last_sync", datetime.utcnow().isoformat())
            self.state.set_state("events_synced", str(events_processed))

            logger.info(f"Google Calendar sync completed. Processed {events_processed} events.")

        except HttpError as e:
            logger.error(f"Google Calendar API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error during Google Calendar sync: {e}")
            raise

    def _process_event(self, event: dict[str, Any]) -> None:
        """Process a single calendar event."""
        event_id = event["id"]
        summary = event.get("summary", "No Title")

        # Create a text representation of the event
        event_text = self._format_event_text(event)

        # Check if content has changed
        content_id = f"calendar:{event_id}"
        if not self.manifest.is_content_changed(content_id, event_text):
            logger.debug(f"Event unchanged: {summary}")
            return

        # Prepare metadata
        metadata = {
            "source": "google_calendar",
            "event_id": event_id,
            "title": summary,
            "description": event.get("description", ""),
            "start_time": event.get("start", {}).get("dateTime"),
            "end_time": event.get("end", {}).get("dateTime"),
            "all_day": "date" in event.get("start", {}),
            "location": event.get("location", ""),
            "attendees": [attendee.get("email", "") for attendee in event.get("attendees", [])],
            "creator": event.get("creator", {}).get("email", ""),
            "organizer": event.get("organizer", {}).get("email", ""),
            "created": event.get("created"),
            "updated": event.get("updated"),
            "status": event.get("status", ""),
            "visibility": event.get("visibility", ""),
            "url": event.get("htmlLink", ""),
        }

        # Index the content
        self.index_content(event_text, metadata)
        logger.info(f"Indexed event: {summary}")

    def _format_event_text(self, event: dict[str, Any]) -> str:
        """Format event data as text for indexing."""
        lines = []

        # Basic info
        lines.append(f"Title: {event.get('summary', 'No Title')}")

        if event.get("description"):
            lines.append(f"Description: {event['description']}")

        # Time information
        start = event.get("start", {})
        end = event.get("end", {})

        if "dateTime" in start:
            start_time = start["dateTime"]
            lines.append(f"Start: {start_time}")
        else:
            lines.append(f"Start Date: {start.get('date', 'Unknown')}")

        if "dateTime" in end:
            end_time = end["dateTime"]
            lines.append(f"End: {end_time}")
        else:
            lines.append(f"End Date: {end.get('date', 'Unknown')}")

        # Location
        if event.get("location"):
            lines.append(f"Location: {event['location']}")

        # Attendees
        attendees = event.get("attendees", [])
        if attendees:
            lines.append("Attendees:")
            for attendee in attendees:
                email = attendee.get("email", "")
                name = attendee.get("displayName", email)
                response_status = attendee.get("responseStatus", "needsAction")
                lines.append(f"  - {name} ({email}) - {response_status}")

        # Creator and organizer
        if event.get("creator"):
            creator_email = event["creator"].get("email", "")
            creator_name = event["creator"].get("displayName", creator_email)
            lines.append(f"Creator: {creator_name} ({creator_email})")

        if event.get("organizer"):
            organizer_email = event["organizer"].get("email", "")
            organizer_name = event["organizer"].get("displayName", organizer_email)
            lines.append(f"Organizer: {organizer_name} ({organizer_email})")

        # Status and visibility
        if event.get("status"):
            lines.append(f"Status: {event['status']}")

        if event.get("visibility"):
            lines.append(f"Visibility: {event['visibility']}")

        return "\n".join(lines)

    def list_calendars(self) -> list[dict[str, Any]]:
        """List all calendars accessible to the user."""
        try:
            calendar_list = self.service.calendarList().list(maxResults=250).execute()
            return calendar_list.get("items", [])

        except HttpError as e:
            logger.error(f"Error listing calendars: {e}")
            return []
