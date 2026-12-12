"""The only place that queries saved schedules and blocked periods."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.errors import NotFoundError
from backend.modules.availability.domain import BlockedPeriod, WeeklySchedule
from backend.modules.availability.mapping import blocked_periods_table, weekly_schedules_table


class AvailabilityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, item: WeeklySchedule | BlockedPeriod) -> None:
        self._session.add(item)
        self._session.flush()  # assigns the id

    def schedule_of(self, provider_id: int) -> WeeklySchedule:
        """The provider's schedule; a new, empty one when they have not set any hours yet."""
        query = select(WeeklySchedule).where(weekly_schedules_table.c.provider_id == provider_id)
        return self._session.scalars(query).one_or_none() or WeeklySchedule(provider_id)

    def upcoming_blocks(self, provider_id: int, now: datetime) -> list[BlockedPeriod]:
        """Blocked periods that have not ended yet, soonest first."""
        columns = blocked_periods_table.c
        query = (
            select(BlockedPeriod)
            .where(columns.provider_id == provider_id, columns.ends_at > now)
            .order_by(columns.starts_at)
        )
        return list(self._session.scalars(query))

    def block(self, block_id: int) -> BlockedPeriod:
        block = self._session.get(BlockedPeriod, block_id)
        if block is None:
            raise NotFoundError("This blocked period was not found.")
        return block

    def remove(self, block: BlockedPeriod) -> None:
        self._session.delete(block)
