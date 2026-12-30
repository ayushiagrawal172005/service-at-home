"""Create the weekly schedule, working hours and blocked period tables."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.create_table(
        "weekly_schedules",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "provider_id",
            sa.Integer,
            sa.ForeignKey("provider_profiles.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("min_notice_hours", sa.Integer, nullable=False),
        sa.Column("max_advance_days", sa.Integer, nullable=False),
    )
    op.create_table(
        "weekly_hours",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "schedule_id",
            sa.Integer,
            sa.ForeignKey("weekly_schedules.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("weekday", sa.Integer, nullable=False),
        sa.Column("starts", sa.Time, nullable=False),
        sa.Column("ends", sa.Time, nullable=False),
    )
    op.create_table(
        "blocked_periods",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "provider_id",
            sa.Integer,
            sa.ForeignKey("provider_profiles.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("starts_at", sa.DateTime, nullable=False),
        sa.Column("ends_at", sa.DateTime, nullable=False),
        sa.Column("reason", sa.String(100), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("blocked_periods")
    op.drop_table("weekly_hours")
    op.drop_table("weekly_schedules")
