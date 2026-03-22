"""Command-line interface for connectors."""

from __future__ import annotations

import logging
import sys

import click
from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table

from .config import ConnectorConfig
from .google_connectors.drive import GoogleDriveConnector
from .google_connectors.calendar import GoogleCalendarConnector

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(console=Console(stderr=True))],
)

logger = logging.getLogger(__name__)
console = Console()


@click.group()
@click.option("--debug", is_flag=True, help="Enable debug logging")
def cli(debug: bool) -> None:
    """FinAgentX Connectors CLI."""
    if debug:
        logging.getLogger().setLevel(logging.DEBUG)


@cli.command()
def init_db() -> None:
    """Initialize the connectors database schema."""
    from .db import init_database

    try:
        init_database()
        console.print("✅ Database initialized successfully", style="green")
    except Exception as e:
        console.print(f"❌ Failed to initialize database: {e}", style="red")
        sys.exit(1)


@cli.group()
def drive() -> None:
    """Google Drive commands."""
    pass


@drive.command()
@click.option("--folder-id", "-f", help="Google Drive folder ID to sync")
@click.option("--credentials", "-c", help="Path to Google credentials JSON file")
def sync(folder_id: str | None, credentials: str | None) -> None:
    """Sync files from Google Drive."""
    config = ConnectorConfig.from_env()

    if folder_id:
        config.google_drive_folder_id = folder_id
    if credentials:
        config.google_credentials_path = credentials

    if not config.google_credentials_path:
        console.print(
            "❌ Google credentials path not configured. Set GOOGLE_CREDENTIALS_PATH or use --credentials",
            style="red",
        )
        sys.exit(1)

    try:
        connector = GoogleDriveConnector(config)
        connector.sync()
        connector.close()
        console.print("✅ Google Drive sync completed", style="green")
    except Exception as e:
        console.print(f"❌ Sync failed: {e}", style="red")
        sys.exit(1)


@drive.command()
@click.option("--credentials", "-c", help="Path to Google credentials JSON file")
def list_folders(credentials: str | None) -> None:
    """List all folders in Google Drive."""
    config = ConnectorConfig.from_env()

    if credentials:
        config.google_credentials_path = credentials

    if not config.google_credentials_path:
        console.print(
            "❌ Google credentials path not configured. Set GOOGLE_CREDENTIALS_PATH or use --credentials",
            style="red",
        )
        sys.exit(1)

    try:
        connector = GoogleDriveConnector(config)
        folders = connector.list_folders()
        connector.close()

        if not folders:
            console.print("No folders found", style="yellow")
            return

        table = Table(title="Google Drive Folders")
        table.add_column("Name", style="cyan")
        table.add_column("ID", style="magenta")
        table.add_column("Parent", style="green")

        for folder in folders:
            table.add_row(
                folder["name"],
                folder["id"],
                folder.get("parents", [""])[0] if folder.get("parents") else "root",
            )

        console.print(table)

    except Exception as e:
        console.print(f"❌ Failed to list folders: {e}", style="red")
        sys.exit(1)


@cli.group()
def calendar() -> None:
    """Google Calendar commands."""
    pass


@calendar.command(name="sync")
@click.option("--calendar-id", help="Google Calendar ID to sync (default: primary)")
@click.option("--credentials", "-c", help="Path to Google credentials JSON file")
def sync_events(calendar_id: str | None, credentials: str | None) -> None:
    """Sync events from Google Calendar."""
    config = ConnectorConfig.from_env()

    if calendar_id:
        config.google_calendar_id = calendar_id
    if credentials:
        config.google_credentials_path = credentials

    if not config.google_credentials_path:
        console.print(
            "❌ Google credentials path not configured. Set GOOGLE_CREDENTIALS_PATH or use --credentials",
            style="red",
        )
        sys.exit(1)

    try:
        connector = GoogleCalendarConnector(config)
        connector.sync()
        connector.close()
        console.print("✅ Google Calendar sync completed", style="green")
    except Exception as e:
        console.print(f"❌ Sync failed: {e}", style="red")
        sys.exit(1)


@calendar.command(name="list-calendars")
@click.option("--credentials", "-c", help="Path to Google credentials JSON file")
def list_calendars(credentials: str | None) -> None:
    """List all accessible calendars."""
    config = ConnectorConfig.from_env()

    if credentials:
        config.google_credentials_path = credentials

    if not config.google_credentials_path:
        console.print(
            "❌ Google credentials path not configured. Set GOOGLE_CREDENTIALS_PATH or use --credentials",
            style="red",
        )
        sys.exit(1)

    try:
        connector = GoogleCalendarConnector(config)
        calendars = connector.list_calendars()
        connector.close()

        if not calendars:
            console.print("No calendars found", style="yellow")
            return

        table = Table(title="Google Calendars")
        table.add_column("Name", style="cyan")
        table.add_column("ID", style="magenta")
        table.add_column("Primary", style="green")

        for cal in calendars:
            table.add_row(cal["summary"], cal["id"], "✓" if cal.get("primary") else "")

        console.print(table)

    except Exception as e:
        console.print(f"❌ Failed to list calendars: {e}", style="red")
        sys.exit(1)


@cli.command()
def status() -> None:
    """Show connector status and configuration."""
    config = ConnectorConfig.from_env()

    table = Table(title="Connector Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="magenta")

    # Database
    table.add_row("Database URL", config.database_url)

    # OAuth2
    table.add_row("OAuth2 Enabled", str(config.connector_oauth2_enabled))
    table.add_row("OAuth2 Client ID", config.connector_oauth2_client_id)
    table.add_row(
        "OAuth2 Client Secret", "***" if config.connector_oauth2_client_secret else ""
    )

    # Google
    table.add_row(
        "Google Credentials Path", config.google_credentials_path or "Not set"
    )
    table.add_row("Google Drive Folder ID", config.google_drive_folder_id or "Not set")
    table.add_row("Google Calendar ID", config.google_calendar_id)

    # Index
    table.add_row("Index Endpoint", config.index_endpoint)

    console.print(table)


def main() -> None:
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
