"""Booking endpoints: customers request bookings; providers accept and carry them out."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.core.database import DbSession
from backend.modules.admin.audit_log import AuditLog
from backend.modules.auth.dependencies import CurrentUser
from backend.modules.availability.repository import AvailabilityRepository
from backend.modules.bookings.conflict_checker import ConflictChecker
from backend.modules.bookings.domain import Action, BookingStatus
from backend.modules.bookings.repository import BookingRepository
from backend.modules.bookings.schemas import ActionRequest, BookingRequest, BookingView
from backend.modules.bookings.service import BookingService, Side
from backend.modules.listings.repository import ListingRepository
from backend.modules.providers.repository import ProviderRepository

router = APIRouter(tags=["bookings"])


def get_booking_service(session: DbSession) -> BookingService:
    return BookingService(
        BookingRepository(session),
        ListingRepository(session),
        ProviderRepository(session),
        AvailabilityRepository(session),
        ConflictChecker(session),
        AuditLog(session),
    )


BookingServiceDep = Annotated[BookingService, Depends(get_booking_service)]


@router.post("/api/bookings", status_code=status.HTTP_201_CREATED)
def request_booking(
    body: BookingRequest, user: CurrentUser, bookings: BookingServiceDep
) -> BookingView:
    """Ask a provider for a service at a time. The booking stays pending until they accept."""
    booking = bookings.request(
        user, body.listing_id, body.starts_at, body.units, body.address_id, body.notes
    )
    return BookingView.of(booking, user)


@router.get("/api/bookings")
def list_bookings(
    user: CurrentUser,
    bookings: BookingServiceDep,
    side: Annotated[Side, Query(alias="as")] = Side.CUSTOMER,
    status: BookingStatus | None = None,
) -> list[BookingView]:
    """Bookings you made, or with `as=provider` the ones customers made with you.
    Latest first."""
    return [BookingView.of(booking, user) for booking in bookings.mine(user, side, status)]


@router.get("/api/bookings/{booking_id}")
def read_booking(booking_id: int, user: CurrentUser, bookings: BookingServiceDep) -> BookingView:
    return BookingView.of(bookings.view(user, booking_id), user)


@router.put("/api/bookings/{booking_id}/{action}")
def move_booking(
    booking_id: int,
    action: Action,
    user: CurrentUser,
    bookings: BookingServiceDep,
    body: ActionRequest | None = None,
) -> BookingView:
    """Accept, reject, start, complete or cancel a booking, with an optional reason."""
    reason = body.reason if body else ""
    return BookingView.of(bookings.move(user, booking_id, action, reason), user)
