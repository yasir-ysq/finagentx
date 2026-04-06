"""rename_user_id_to_user_email

Revision ID: a1b2c3d4e5f6
Revises: 6ac26502d177
Create Date: 2026-04-05 22:30:00.000000

"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "a1b2c3d4e5f6"
down_revision = "6ac26502d177"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Rename user_id column to user_email in oauth_tokens table."""
    # Rename the column
    op.alter_column(
        "oauth_tokens",
        "user_id",
        new_column_name="user_email",
        existing_type=sa.String(length=100),
        type_=sa.String(length=255),
        schema="connectors",
    )


def downgrade() -> None:
    """Revert user_email column back to user_id."""
    op.alter_column(
        "oauth_tokens",
        "user_email",
        new_column_name="user_id",
        existing_type=sa.String(length=255),
        type_=sa.String(length=100),
        schema="connectors",
    )
