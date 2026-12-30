"""Maps working hours, schedules and blocked periods to their tables."""

from sqlalchemy import Column, ForeignKey, Integer, String, Table, Time
from sqlalchemy.orm import relationship

from backend.core.database import UtcDateTime, mapper_registry, timestamp_columns
from backend.modules.availability.domain import BlockedPeriod, WeeklySchedule, WorkingHours

weekly_schedules_table = Table(
    "weekly_schedules",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("provider_id", ForeignKey("provider_profiles.id"), nullable=False, unique=True),
    Column("min_notice_hours", Integer, nullable=False),
    Column("max_advance_days", Integer, nullable=False),
    *timestamp_columns(),
)

weekly_hours_table = Table(
    "weekly_hours",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("schedule_id", ForeignKey("weekly_schedules.id"), nullable=False, index=True),
    Column("weekday", Integer, nullable=False),
    Column("starts", Time, nullable=False),  # Indian time
    Column("ends", Time, nullable=False),
    *timestamp_columns(),
)

blocked_periods_table = Table(
    "blocked_periods",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("provider_id", ForeignKey("provider_profiles.id"), nullable=False, index=True),
    Column("starts_at", UtcDateTime, nullable=False),
    Column("ends_at", UtcDateTime, nullable=False),
    Column("reason", String(100), nullable=False),
    *timestamp_columns(),
)

mapper_registry.map_imperatively(WorkingHours, weekly_hours_table)
mapper_registry.map_imperatively(
    WeeklySchedule,
    weekly_schedules_table,
    properties={
        "hours": relationship(
            WorkingHours,
            cascade="all, delete-orphan",
            lazy="selectin",
            order_by=(weekly_hours_table.c.weekday, weekly_hours_table.c.starts),
        )
    },
)
mapper_registry.map_imperatively(BlockedPeriod, blocked_periods_table)
