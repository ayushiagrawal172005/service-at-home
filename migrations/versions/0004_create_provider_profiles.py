"""Create the provider_profiles table."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.create_table(
        "provider_profiles",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False, unique=True),
        sa.Column("display_name", sa.String(80), nullable=False),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("bio", sa.String(1000), nullable=False),
        sa.Column("years_experience", sa.Integer, nullable=False),
        sa.Column("city", sa.String(60), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, index=True),
        sa.Column("verification_note", sa.String(500), nullable=False),
        sa.Column("verified_on", sa.Date, nullable=True),
    )


def downgrade() -> None:
    op.drop_table("provider_profiles")
