"""Command-line interface for connectors."""

from __future__ import annotations

import logging
import sys

import click
from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table

from config import ConnectorConfig
from google_calendar.calendar import GoogleCalendarConnector
from google_drive.drive import GoogleDriveConnector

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
@click.option("--credentials", "-c", help="Path to Google service account credentials JSON file")
@click.option(
    "--oauth",
    is_flag=True,
    help="Use OAuth user authentication instead of service account",
)
@click.option(
    "--user-email",
    "-u",
    help="User email for OAuth token storage (required for OAuth mode)",
)
def sync(folder_id: str | None, credentials: str | None, oauth: bool, user_email: str | None) -> None:
    """Sync files from Google Drive."""
    config = ConnectorConfig.from_env()

    if folder_id:
        config.google_drive_folder_id = folder_id
    if credentials:
        config.google_credentials_path = credentials
    if oauth:
        config.google_auth_mode = "oauth"

    # Validate credentials based on auth mode
    if config.google_auth_mode == "oauth":
        if not config.google_oauth_client_id or not config.google_oauth_client_secret:
            console.print(
                "❌ OAuth mode requires CONNECTOR_GOOGLE_OAUTH_CLIENT_ID and CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET",
                style="red",
            )
            sys.exit(1)
        if not user_email:
            console.print(
                "❌ OAuth mode requires --user-email parameter",
                style="red",
            )
            sys.exit(1)
    else:
        if not config.google_credentials_path:
            console.print(
                "❌ Service account mode requires credentials. Set CONNECTOR_GOOGLE_CREDENTIALS_PATH or use --credentials",
                style="red",
            )
            sys.exit(1)

    try:
        connector = GoogleDriveConnector(user_email=user_email, config=config)
        connector.sync()
        connector.close()
        console.print("✅ Google Drive sync completed", style="green")
    except Exception as e:
        console.print(f"❌ Sync failed: {e}", style="red")
        sys.exit(1)


@drive.command()
@click.option("--credentials", "-c", help="Path to Google service account credentials JSON file")
@click.option(
    "--oauth",
    is_flag=True,
    help="Use OAuth user authentication instead of service account",
)
@click.option(
    "--user-email",
    "-u",
    help="User email for OAuth token storage (required for OAuth mode)",
)
def list_files(credentials: str | None, oauth: bool, user_email: str | None) -> None:
    """List all files in Google Drive."""
    config = ConnectorConfig.from_env()

    if credentials:
        config.google_credentials_path = credentials
    if oauth:
        config.google_auth_mode = "oauth"

    # Validate credentials based on auth mode
    if config.google_auth_mode == "oauth":
        if not config.google_oauth_client_id or not config.google_oauth_client_secret:
            console.print(
                "❌ OAuth mode requires CONNECTOR_GOOGLE_OAUTH_CLIENT_ID and CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET",
                style="red",
            )
            sys.exit(1)
        if not user_email:
            console.print(
                "❌ OAuth mode requires --user-email parameter",
                style="red",
            )
            sys.exit(1)
    else:
        if not config.google_credentials_path:
            console.print(
                "❌ Service account mode requires credentials. Set CONNECTOR_GOOGLE_CREDENTIALS_PATH or use --credentials",
                style="red",
            )
            sys.exit(1)

    try:
        connector = GoogleDriveConnector(user_email=user_email, config=config)
        # List all files the user/service account can access
        results = (
            connector.service.files()
            .list(
                q="trashed=false",
                fields="files(id, name, mimeType, size, modifiedTime, parents)",
                pageSize=50,
            )
            .execute()
        )

        files = results.get("files", [])
        connector.close()

        if not files:
            if config.google_auth_mode == "oauth":
                console.print("No files found in your Google Drive.", style="yellow")
            else:
                console.print(
                    "No files found. Service account needs access to Drive folders.",
                    style="yellow",
                )
                console.print("\nTo give access:", style="cyan")
                console.print("1. Create a folder in your Google Drive", style="white")
                console.print("2. Share it with your service account email", style="white")
                console.print("3. Try again", style="white")
            return

        auth_mode_label = "OAuth User" if config.google_auth_mode == "oauth" else "Service Account"
        table = Table(title=f"Google Drive Files ({auth_mode_label})")
        table.add_column("Name", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Size", style="green")
        table.add_column("ID", style="yellow")

        for file in files:
            file_type = (
                "Folder"
                if file["mimeType"] == "application/vnd.google-apps.folder"
                else file["mimeType"].split(".")[-1]
                if "." in file["mimeType"]
                else file["mimeType"]
            )
            size = file.get("size", "N/A")
            if size != "N/A":
                size = (
                    f"{int(size) / 1024:.1f} KB" if int(size) < 1024 * 1024 else f"{int(size) / (1024 * 1024):.1f} MB"
                )

            table.add_row(
                file["name"],
                file_type,
                size,
                file["id"][:10] + "..." if len(file["id"]) > 10 else file["id"],
            )

        console.print(table)

    except Exception as e:
        console.print(f"❌ Failed to list files: {e}", style="red")
        sys.exit(1)


@drive.command()
@click.option("--credentials", "-c", help="Path to Google service account credentials JSON file")
@click.option(
    "--oauth",
    is_flag=True,
    help="Use OAuth user authentication instead of service account",
)
@click.option(
    "--user-email",
    "-u",
    help="User email for OAuth token storage (required for OAuth mode)",
)
def list_folders(credentials: str | None, oauth: bool, user_email: str | None) -> None:
    """List all folders in Google Drive."""
    config = ConnectorConfig.from_env()

    if credentials:
        config.google_credentials_path = credentials
    if oauth:
        config.google_auth_mode = "oauth"

    # Validate credentials based on auth mode
    if config.google_auth_mode == "oauth":
        if not config.google_oauth_client_id or not config.google_oauth_client_secret:
            console.print(
                "❌ OAuth mode requires CONNECTOR_GOOGLE_OAUTH_CLIENT_ID and CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET",
                style="red",
            )
            sys.exit(1)
        if not user_email:
            console.print(
                "❌ OAuth mode requires --user-email parameter",
                style="red",
            )
            sys.exit(1)
    else:
        if not config.google_credentials_path:
            console.print(
                "❌ Service account mode requires credentials. Set CONNECTOR_GOOGLE_CREDENTIALS_PATH or use --credentials",
                style="red",
            )
            sys.exit(1)

    try:
        connector = GoogleDriveConnector(user_email=user_email, config=config)
        folders = connector.list_folders()
        connector.close()

        if not folders:
            console.print("No folders found", style="yellow")
            return

        auth_mode_label = "OAuth User" if config.google_auth_mode == "oauth" else "Service Account"
        table = Table(title=f"Google Drive Folders ({auth_mode_label})")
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
@click.option(
    "--oauth",
    is_flag=True,
    help="Use OAuth user authentication instead of service account",
)
@click.option(
    "--user-email",
    "-u",
    help="User email for OAuth token storage (required for OAuth mode)",
)
def sync_events(calendar_id: str | None, credentials: str | None, oauth: bool, user_email: str | None) -> None:
    """Sync events from Google Calendar."""
    config = ConnectorConfig.from_env()

    if calendar_id:
        config.google_calendar_id = calendar_id
    if credentials:
        config.google_credentials_path = credentials
    if oauth:
        config.google_auth_mode = "oauth"

    # Validate credentials based on auth mode
    if config.google_auth_mode == "oauth":
        if not config.google_oauth_client_id or not config.google_oauth_client_secret:
            console.print(
                "❌ OAuth mode requires CONNECTOR_GOOGLE_OAUTH_CLIENT_ID and CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET",
                style="red",
            )
            sys.exit(1)
        if not user_email:
            console.print(
                "❌ OAuth mode requires --user-email parameter",
                style="red",
            )
            sys.exit(1)
    else:
        if not config.google_credentials_path:
            console.print(
                "❌ Service account mode requires credentials. Set CONNECTOR_GOOGLE_CREDENTIALS_PATH or use --credentials",
                style="red",
            )
            sys.exit(1)

    try:
        connector = GoogleCalendarConnector(user_email=user_email, config=config)
        connector.sync()
        connector.close()
        console.print("✅ Google Calendar sync completed", style="green")
    except Exception as e:
        console.print(f"❌ Sync failed: {e}", style="red")
        sys.exit(1)


@calendar.command(name="list-calendars")
@click.option("--credentials", "-c", help="Path to Google credentials JSON file")
@click.option(
    "--oauth",
    is_flag=True,
    help="Use OAuth user authentication instead of service account",
)
@click.option(
    "--user-email",
    "-u",
    help="User email for OAuth token storage (required for OAuth mode)",
)
def list_calendars(credentials: str | None, oauth: bool, user_email: str | None) -> None:
    """List all accessible calendars."""
    config = ConnectorConfig.from_env()

    if credentials:
        config.google_credentials_path = credentials
    if oauth:
        config.google_auth_mode = "oauth"

    # Validate credentials based on auth mode
    if config.google_auth_mode == "oauth":
        if not config.google_oauth_client_id or not config.google_oauth_client_secret:
            console.print(
                "❌ OAuth mode requires CONNECTOR_GOOGLE_OAUTH_CLIENT_ID and CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET",
                style="red",
            )
            sys.exit(1)
        if not user_email:
            console.print(
                "❌ OAuth mode requires --user-email parameter",
                style="red",
            )
            sys.exit(1)
    else:
        if not config.google_credentials_path:
            console.print(
                "❌ Service account mode requires credentials. Set CONNECTOR_GOOGLE_CREDENTIALS_PATH or use --credentials",
                style="red",
            )
            sys.exit(1)

    try:
        connector = GoogleCalendarConnector(user_email=user_email, config=config)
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


@drive.command()
@click.option("--oauth-client-config", help="Path to Google OAuth client credentials JSON file")
@click.option(
    "--user-email",
    "-u",
    required=True,
    help="User email for OAuth token storage",
)
def auth(oauth_client_config: str | None, user_email: str) -> None:
    """Authenticate with Google Drive using OAuth (opens browser)."""
    import os

    config = ConnectorConfig.from_env()
    config.google_auth_mode = "oauth"

    if oauth_client_config:
        config.google_oauth_client_config_path = oauth_client_config

    if not config.google_oauth_client_config_path and (
        not config.google_oauth_client_id or not config.google_oauth_client_secret
    ):
        console.print(
            "❌ OAuth requires either --oauth-client-config or CONNECTOR_GOOGLE_OAUTH_CLIENT_ID/SECRET",
            style="red",
        )
        console.print("\nTo set up OAuth:", style="cyan")
        console.print("Option 1: Use client config file", style="white")
        console.print(
            "   python -m connectors drive auth --oauth-client-config path/to/client_secret.json",
            style="dim",
        )
        console.print("\nOption 2: Use environment variables", style="white")
        console.print("   export CONNECTOR_GOOGLE_OAUTH_CLIENT_ID=your_client_id", style="dim")
        console.print(
            "   export CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret",
            style="dim",
        )
        console.print("   python -m connectors drive auth", style="dim")
        sys.exit(1)

    try:
        console.print("🔐 Starting OAuth authentication flow...", style="cyan")
        console.print(f"   Authenticating for user: {user_email}\n", style="dim")
        console.print("A browser window will open for Google sign-in.\n", style="dim")

        connector = GoogleDriveConnector(user_email=user_email, config=config)
        connector.close()

        tokens_path = config.google_oauth_tokens_path or "google_oauth_tokens.json"
        if os.path.exists(tokens_path):
            console.print("✅ OAuth authentication successful!", style="green")
            console.print(f"   Tokens saved to: {tokens_path}", style="dim")
            console.print("\nYou can now use --oauth flag with drive commands:", style="cyan")
            console.print("   python -m connectors drive list-files --oauth", style="dim")
        else:
            console.print("❌ OAuth authentication failed", style="red")
            sys.exit(1)
    except Exception as e:
        console.print(f"❌ OAuth authentication failed: {e}", style="red")
        sys.exit(1)


@cli.command()
def status() -> None:
    """Show connector status and configuration."""
    import os

    config = ConnectorConfig.from_env()

    table = Table(title="Connector Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="magenta")

    # Database
    table.add_row("Database URL", config.database_url)

    # FinAgentX OAuth2
    table.add_row("─" * 20, "─" * 30)
    table.add_row("[bold]FinAgentX OAuth2[/bold]", "")
    table.add_row("OAuth2 Enabled", str(config.connector_oauth2_enabled))
    table.add_row("OAuth2 Client ID", config.connector_oauth2_client_id)
    table.add_row("OAuth2 Client Secret", "***" if config.connector_oauth2_client_secret else "")

    # Google Auth
    table.add_row("─" * 20, "─" * 30)
    table.add_row("[bold]Google Authentication[/bold]", "")
    table.add_row("Auth Mode", config.google_auth_mode)
    table.add_row("Service Account Path", config.google_credentials_path or "Not set")
    table.add_row("OAuth Client ID", config.google_oauth_client_id or "Not set")
    table.add_row("OAuth Client Secret", "***" if config.google_oauth_client_secret else "Not set")
    tokens_path = config.google_oauth_tokens_path or "google_oauth_tokens.json"
    tokens_exist = "✓ Found" if os.path.exists(tokens_path) else "Not found"
    table.add_row("OAuth Tokens", f"{tokens_path} ({tokens_exist})")

    # Google Drive/Calendar
    table.add_row("─" * 20, "─" * 30)
    table.add_row("[bold]Google Services[/bold]", "")
    table.add_row("Drive Folder ID", config.google_drive_folder_id or "Not set (all)")
    table.add_row("Calendar ID", config.google_calendar_id)

    # Index
    table.add_row("─" * 20, "─" * 30)
    table.add_row("Index Endpoint", config.index_endpoint)

    console.print(table)


def main() -> None:
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
