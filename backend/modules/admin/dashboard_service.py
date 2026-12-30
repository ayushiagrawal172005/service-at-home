"""The figures on the admin dashboard (PRD 8.1). Read-only, counted by the database."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, FromClause, func, select
from sqlalchemy.orm import Session

from backend.modules.bookings.domain import BookingStatus
from backend.modules.bookings.mapping import bookings_table
from backend.modules.listings.repository import ListingRepository
from backend.modules.providers.domain import VerificationStatus
from backend.modules.providers.mapping import provider_profiles_table
from backend.modules.users.mapping import users_table


@dataclass(frozen=True)
class Figures:
    users: int
    providers: int
    verified_providers: int
    pending_verifications: int
    live_listings: int
    bookings_by_status: dict[BookingStatus, int]
    completed_value_paise: int  # what customers paid for completed bookings
    commission_paise: int  # the platform's share of that


class DashboardService:
    def __init__(self, session: Session, listings: ListingRepository) -> None:
        self._session = session
        self._listings = listings

    def figures(self) -> Figures:
        providers = provider_profiles_table.c
        bookings = bookings_table.c
        completed = bookings.status == BookingStatus.COMPLETED
        return Figures(
            users=self._count(users_table),
            providers=self._count(provider_profiles_table),
            verified_providers=self._count(
                provider_profiles_table, providers.status == VerificationStatus.VERIFIED
            ),
            pending_verifications=self._count(
                provider_profiles_table, providers.status == VerificationStatus.PENDING
            ),
            live_listings=self._listings.count_visible(),
            bookings_by_status=self._bookings_by_status(),
            completed_value_paise=self._sum(bookings.total_paise, completed),
            commission_paise=self._sum(bookings.commission_paise, completed),
        )

    def _count(self, table: FromClause, *conditions: ColumnElement[bool]) -> int:
        query = select(func.count()).select_from(table).where(*conditions)
        return self._session.scalar(query) or 0

    def _sum(self, column: ColumnElement[Any], condition: ColumnElement[bool]) -> int:
        return self._session.scalar(select(func.sum(column)).where(condition)) or 0

    def _bookings_by_status(self) -> dict[BookingStatus, int]:
        """Every status, so ones with no bookings show as 0."""
        status = bookings_table.c.status
        counted = self._session.execute(select(status, func.count()).group_by(status))
        found = {BookingStatus(row[0]): row[1] for row in counted}
        return {each: found.get(each, 0) for each in BookingStatus}
