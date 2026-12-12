"""Keeps a provider from being booked twice for the same time (business rule 4)."""

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from backend.core.errors import ConflictError
from backend.modules.availability.domain import TimeSlot
from backend.modules.bookings.domain import BUSY_STATUSES
from backend.modules.bookings.mapping import bookings_table
from backend.modules.providers.mapping import provider_profiles_table


class ConflictChecker:
    def __init__(self, session: Session) -> None:
        self._session = session

    def ensure_free(self, provider_id: int, slot: TimeSlot, ignoring_id: int | None = None) -> None:
        """Refuses the slot if it overlaps an accepted or in-progress booking. The provider's
        row stays locked until the transaction ends, so two requests cannot both pass."""
        self._lock(provider_id)
        columns = bookings_table.c
        clash = exists().where(
            columns.provider_id == provider_id,
            columns.status.in_(BUSY_STATUSES),
            columns.starts_at < slot.ends_at,
            columns.ends_at > slot.starts_at,  # back-to-back bookings do not clash
            columns.id != (ignoring_id or 0),
        )
        if self._session.scalar(select(clash)):
            raise ConflictError(
                "The provider is already booked at this time. Choose another time.",
                field="starts_at",
            )

    def _lock(self, provider_id: int) -> None:
        # PostgreSQL holds the row lock; SQLite already lets only one writer in at a time.
        query = (
            select(provider_profiles_table.c.id)
            .where(provider_profiles_table.c.id == provider_id)
            .with_for_update()
        )
        self._session.execute(query)
