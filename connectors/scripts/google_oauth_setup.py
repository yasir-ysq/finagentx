#!/usr/bin/env python3
"""Helper script to set up Google OAuth tokens.

This script runs the OAuth flow on your local machine and saves the tokens
directly to PostgreSQL for use by the connector.

Usage:
    python scripts/google_oauth_setup.py --user-email your@email.com --provider google_drive
"""

import argparse
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path to import from connectors package
sys.path.insert(0, str(Path(__file__).parent.parent))
# Add repo root to path to import shared module
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from google_auth_oauthlib.flow import InstalledAppFlow

from config import config
from db import get_db_session
from db.models import OAuthToken

# OAuth scopes
DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
CALENDAR_SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
ALL_SCOPES = DRIVE_SCOPES + CALENDAR_SCOPES


def save_tokens_to_db(credentials, user_email: str, provider: str) -> None:
    """Save OAuth tokens to PostgreSQL database."""
    with get_db_session() as session:
        # Check if token exists
        token_record = (
            session.query(OAuthToken)
            .filter(
                OAuthToken.provider == provider,
                OAuthToken.user_email == user_email,
            )
            .first()
        )

        # Calculate expiry time (Google tokens typically expire in 1 hour)
        expires_at = None
        if credentials.expiry:
            expires_at = credentials.expiry
        else:
            # Default to 1 hour from now if not provided
            expires_at = datetime.utcnow() + timedelta(hours=1)

        token_data = {
            "access_token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": ",".join(credentials.scopes) if credentials.scopes else "",
            "expires_at": expires_at,
            "is_active": True,
            "updated_at": datetime.utcnow(),
        }

        if token_record:
            # Update existing
            for key, value in token_data.items():
                setattr(token_record, key, value)
            print(f"✅ Updated existing OAuth tokens for {user_email} ({provider})")
        else:
            # Create new
            token_record = OAuthToken(provider=provider, user_email=user_email, **token_data)
            session.add(token_record)
            print(f"✅ Created new OAuth tokens for {user_email} ({provider})")


def main():
    parser = argparse.ArgumentParser(description="Set up Google OAuth tokens in PostgreSQL")
    parser.add_argument("--user-email", required=True, help="User email for the OAuth flow")
    parser.add_argument(
        "--provider",
        choices=["google_drive", "google_calendar", "google"],
        default="google",
        help="Provider type (google for both drive and calendar)",
    )
    parser.add_argument(
        "--client-secret-file",
        default=None,
        help="Path to Google OAuth client secret JSON file (optional if using env vars)",
    )

    args = parser.parse_args()

    # Determine scopes based on provider
    if args.provider == "google_drive":
        scopes = DRIVE_SCOPES
        providers = ["google_drive"]
    elif args.provider == "google_calendar":
        scopes = CALENDAR_SCOPES
        providers = ["google_calendar"]
    else:  # google (both)
        scopes = ALL_SCOPES
        providers = ["google_drive", "google_calendar"]

    print(f"🔐 Starting OAuth flow for {args.user_email}")
    print(f"   Provider(s): {', '.join(providers)}")
    print(f"   Scopes: {', '.join(scopes)}")

    try:
        # Try to use client secret file first, then fall back to env vars
        if args.client_secret_file and os.path.exists(args.client_secret_file):
            print(f"   Using client secret file: {args.client_secret_file}")
            flow = InstalledAppFlow.from_client_secrets_file(args.client_secret_file, scopes=scopes)
        elif config.google_oauth_client_id and config.google_oauth_client_secret:
            # Build client config from env vars
            print("   Using client ID and secret from environment/secrets")
            client_config = {
                "installed": {
                    "client_id": config.google_oauth_client_id,
                    "client_secret": config.google_oauth_client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                    "redirect_uris": ["http://localhost"],
                }
            }
            flow = InstalledAppFlow.from_client_config(client_config, scopes=scopes)
        else:
            print("❌ Error: No Google OAuth credentials found!")
            print("\nTo configure Google OAuth credentials:")
            print("  1. Go to https://console.cloud.google.com/apis/credentials")
            print("  2. Create OAuth 2.0 Client ID (Desktop app)")
            print("  3. Set CONNECTOR_GOOGLE_OAUTH_CLIENT_ID in connectors/.env")
            print("  4. Set client secret in secrets/google_oauth_client_secret.txt")
            print("\nAlternatively, you can use --client-secret-file with a downloaded JSON file")
            return 1

        print("\nA browser window will open for Google sign-in...")

        # This will open a browser window (port=0 means auto-select available port)
        credentials = flow.run_local_server(
            port=0, prompt="consent", success_message="Authentication successful! You can close this window."
        )

        # Save tokens to database for each provider
        for provider in providers:
            save_tokens_to_db(credentials, args.user_email, provider)

        print("\n✅ OAuth tokens saved to PostgreSQL database")
        print("\nYou can now use the connector:")
        print(f"   make sync-drive USER_EMAIL={args.user_email}           # from connectors/")
        print(f"   make -C connectors sync-drive USER_EMAIL={args.user_email}  # from repo root")

        return 0

    except Exception as e:
        print(f"\n❌ OAuth flow failed: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
