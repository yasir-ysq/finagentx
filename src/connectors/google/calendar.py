"""Google Calendar connector."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta
from typing import Any

from google.auth import default
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from ..base import BaseConnector

logger = logging.getLogger(__name__)


class GoogleCalendarConnector(BaseConnector):
    """Connector for Google Calendar."""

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
                scopes=["https://www.googleapis.com/auth/calendar.readonly"],
            )
        else:
            # Try default credentials (ADC)
            try:
                credentials, _ = default(
                    scopes=["https://www.googleapis.com/auth/calendar.readonly"]
                )
            except Exception as e:
                logger.warning(f"Could not use default credentials: {e}")

        if not credentials:
            raise RuntimeError(
                "No valid Google credentials found. Set GOOGLE_CREDENTIALS_PATH or configure ADC."
            )

        # Build the Calendar API service
        self.service = build("calendar", "v3", credentials=credentials)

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

            logger.info(
                f"Google Calendar sync completed. Processed {events_processed} events."
            )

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
            "attendees": [
                attendee.get("email", "") for attendee in event.get("attendees", [])
            ],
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
