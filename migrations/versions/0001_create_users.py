"""Create the users table."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("full_name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("phone", sa.String(10), nullable=False, unique=True),
        sa.Column("city", sa.String(60), nullable=False),
        sa.Column("password_hash", sa.String(60), nullable=False),
        sa.Column("is_admin", sa.Boolean, nullable=False),
        sa.Column("session_version", sa.Integer, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("users")
