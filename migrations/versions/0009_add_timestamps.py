"""Record when every row was added and last changed."""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"

TABLES = (
    "users",
    "addresses",
    "categories",
    "provider_profiles",
    "listings",
    "weekly_schedules",
    "weekly_hours",
    "blocked_periods",
    "bookings",
    "booking_events",
    "audit_entries",
)
COLUMNS = ("created_at", "updated_at")


def upgrade() -> None:
    # Rows that already exist are stamped with the time of this migration.
    migrated_at = datetime.now(UTC).replace(tzinfo=None)
    for name in TABLES:
        with op.batch_alter_table(name) as table:
            for column in COLUMNS:
                table.add_column(sa.Column(column, sa.DateTime, nullable=True))
        rows = sa.table(name, *(sa.column(column, sa.DateTime) for column in COLUMNS))
        op.execute(rows.update().values(dict.fromkeys(COLUMNS, migrated_at)))
        with op.batch_alter_table(name) as table:
            for column in COLUMNS:
                table.alter_column(column, existing_type=sa.DateTime, nullable=False)


def downgrade() -> None:
    for name in TABLES:
        with op.batch_alter_table(name) as table:
            for column in COLUMNS:
                table.drop_column(column)
