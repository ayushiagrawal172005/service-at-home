"""Create the listings table."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.create_table(
        "listings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "provider_id",
            sa.Integer,
            sa.ForeignKey("provider_profiles.id"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "category_id", sa.Integer, sa.ForeignKey("categories.id"), nullable=False, index=True
        ),
        sa.Column("title", sa.String(100), nullable=False),
        sa.Column("description", sa.String(2000), nullable=False),
        sa.Column("pricing_model", sa.String(10), nullable=False),
        sa.Column("price_paise", sa.Integer, nullable=False),
        sa.Column("min_units", sa.Integer, nullable=False),
        sa.Column("max_units", sa.Integer, nullable=False),
        sa.Column("duration_minutes", sa.Integer, nullable=True),
        sa.Column("city", sa.String(60), nullable=False, index=True),
        sa.Column("is_active", sa.Boolean, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("listings")
