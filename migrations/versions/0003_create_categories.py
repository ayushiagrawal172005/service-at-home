"""Create the categories table."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "parent_id", sa.Integer, sa.ForeignKey("categories.id"), nullable=True, index=True
        ),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("slug", sa.String(70), nullable=False, unique=True),
        sa.Column("description", sa.String(300), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.Column("commission_bps", sa.Integer, nullable=True),
        sa.Column("sort_order", sa.Integer, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("categories")
