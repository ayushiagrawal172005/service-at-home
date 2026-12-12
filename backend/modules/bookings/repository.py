"""The only place that queries saved bookings."""

from sqlalchemy import ColumnElement, select, true
from sqlalchemy.orm import Session

from backend.core.errors import NotFoundError
from backend.modules.bookings.domain import NOT_FOUND, Booking, BookingStatus
from backend.modules.bookings.mapping import bookings_table


class BookingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, booking: Booking) -> None:
        self._session.add(booking)
        self._session.flush()  # assigns the id

    def get(self, booking_id: int) -> Booking:
        booking = self._session.get(Booking, booking_id)
        if booking is None:
            raise NotFoundError(NOT_FOUND)
        return booking

    def for_customer(self, user_id: int, status: BookingStatus | None) -> list[Booking]:
        return self._list(bookings_table.c.customer_id == user_id, status)

    def for_provider(self, provider_id: int, status: BookingStatus | None) -> list[Booking]:
        return self._list(bookings_table.c.provider_id == provider_id, status)

    def everyone(self, status: BookingStatus | None) -> list[Booking]:
        return self._list(true(), status)

    def _list(self, whose: ColumnElement[bool], status: BookingStatus | None) -> list[Booking]:
        """Latest start first."""
        query = select(Booking).where(whose).order_by(bookings_table.c.starts_at.desc())
        if status is not None:
            query = query.where(bookings_table.c.status == status)
        return list(self._session.scalars(query))
