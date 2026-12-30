"""Use cases for customers requesting bookings and providers working through them."""

from datetime import UTC, datetime
from enum import StrEnum

from backend.core.errors import NotFoundError, PermissionDeniedError
from backend.modules.admin.audit_log import AuditLog, with_note
from backend.modules.admin.domain import AuditAction
from backend.modules.availability.domain import ensure_available
from backend.modules.availability.repository import AvailabilityRepository
from backend.modules.bookings.conflict_checker import ConflictChecker
from backend.modules.bookings.domain import NOT_FOUND, Action, Booking, BookingStatus, Party
from backend.modules.bookings.repository import BookingRepository
from backend.modules.listings.repository import ListingRepository
from backend.modules.pricing.strategies import strategy_for
from backend.modules.providers.repository import ProviderRepository
from backend.modules.users.domain import User


class Side(StrEnum):
    """Which of your bookings to list: the ones you made, or the ones made with you."""

    CUSTOMER = "customer"
    PROVIDER = "provider"


class BookingService:
    def __init__(
        self,
        bookings: BookingRepository,
        listings: ListingRepository,
        providers: ProviderRepository,
        availability: AvailabilityRepository,
        conflicts: ConflictChecker,
        audit: AuditLog,
    ) -> None:
        self._bookings = bookings
        self._listings = listings
        self._providers = providers
        self._availability = availability
        self._conflicts = conflicts
        self._audit = audit

    def request(
        self,
        customer: User,
        listing_id: int,
        starts_at: datetime,
        units: int,
        address_id: int,
        notes: str,
    ) -> Booking:
        now = datetime.now(UTC)
        listing = self._listings.get(listing_id)
        booking = Booking.request(
            customer=customer,
            listing=listing,
            quote=listing.quote(starts_at, units),
            address=customer.address(address_id),
            notes=notes,
            now=now,
        )
        provider_id = booking.provider.id
        ensure_available(
            self._availability.schedule_of(provider_id),
            self._availability.upcoming_blocks(provider_id, now),
            booking.slot,
            now,
            whole_days=strategy_for(booking.pricing_model).books_whole_days,
        )
        self._conflicts.ensure_free(provider_id, booking.slot)
        self._bookings.save(booking)
        return booking

    def everyone(self, status: BookingStatus | None) -> list[Booking]:
        """Every booking on the platform, for administrators."""
        return self._bookings.everyone(status)

    def view(self, user: User, booking_id: int) -> Booking:
        """Only the customer, the provider and administrators see a booking."""
        booking = self._bookings.get(booking_id)
        if booking.party_of(user) is None:
            raise NotFoundError(NOT_FOUND)
        return booking

    def mine(self, user: User, side: Side, status: BookingStatus | None) -> list[Booking]:
        if side is Side.CUSTOMER:
            return self._bookings.for_customer(user.id, status)
        provider = self._providers.find_by_user(user.id)
        if provider is None:
            raise PermissionDeniedError("Set up your provider profile first.")
        return self._bookings.for_provider(provider.id, status)

    def move(self, user: User, booking_id: int, action: Action, reason: str) -> Booking:
        booking = self.view(user, booking_id)
        booking.perform(action, user, datetime.now(UTC), reason)
        if action is Action.ACCEPT:
            # Another request for this time may have been accepted since this one arrived.
            self._conflicts.ensure_free(booking.provider.id, booking.slot, ignoring_id=booking.id)
        self._bookings.save(booking)
        if booking.events[-1].party is Party.ADMIN:
            details = with_note(f"#{booking.id} {booking.service_title}", reason)
            self._audit.record(user, AuditAction.CANCEL_BOOKING, booking.id, details)
        return booking
