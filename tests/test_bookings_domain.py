from datetime import UTC, datetime

import pytest

from backend.core.errors import ConflictError, InvalidInputError, PermissionDeniedError
from backend.modules.bookings.domain import Action, Booking, BookingStatus, Party
from backend.modules.listings.domain import Listing
from backend.modules.users.domain import AccountDetails, AddressDetails, User
from tests.test_listings_domain import category, details, verified_provider

NOW = datetime(2026, 12, 14, 4, 30, tzinfo=UTC)
START = datetime(2026, 12, 21, 4, 30, tzinfo=UTC)


def person(user_id: int, name: str, phone: str) -> User:
    account = AccountDetails.create(
        full_name=name, email=f"{phone}@example.com", phone=phone, city="Jaipur"
    )
    user = User(account, password_hash="hash")
    user.id = user_id
    return user


def fan_listing() -> Listing:
    provider = verified_provider()
    provider.user.id = 1
    return Listing(provider, category(), details())


def booking_by(customer: User, listing: Listing | None = None) -> Booking:
    listing = listing or fan_listing()
    address = customer.add_address(
        AddressDetails.create(
            label="Home",
            line1="Flat 4, Shanti Apartments",
            line2="MG Road",
            city="Jaipur",
            state="Rajasthan",
            pincode="302001",
        )
    )
    return Booking.request(
        customer=customer,
        listing=listing,
        quote=listing.quote(START, 1),
        address=address,
        notes="Please bring a ladder.",
        now=NOW,
    )


@pytest.fixture
def customer() -> User:
    return person(2, "Ayesha Khan", "9876543210")


@pytest.fixture
def booking(customer: User) -> Booking:
    return booking_by(customer)


def test_a_new_booking_is_pending_and_keeps_copies_of_what_was_agreed(booking: Booking) -> None:
    assert booking.status is BookingStatus.PENDING
    assert booking.service_title == "Ceiling fan installation"
    assert booking.total_paise == 49900
    assert booking.address_text == "Flat 4, Shanti Apartments, MG Road, Jaipur, Rajasthan 302001"
    assert [(event.from_status, event.to_status) for event in booking.events] == [
        (None, BookingStatus.PENDING)
    ]


def test_a_provider_cannot_book_their_own_service() -> None:
    listing = fan_listing()

    with pytest.raises(InvalidInputError) as problem:
        booking_by(listing.provider.user, listing)

    assert problem.value.field == "listing_id"


def test_the_provider_takes_a_booking_from_request_to_done(booking: Booking) -> None:
    provider = booking.provider.user
    for action in (Action.ACCEPT, Action.START, Action.COMPLETE):
        booking.perform(action, provider, NOW)

    assert booking.status is BookingStatus.COMPLETED
    assert [event.to_status for event in booking.events] == [
        BookingStatus.PENDING,
        BookingStatus.ACCEPTED,
        BookingStatus.IN_PROGRESS,
        BookingStatus.COMPLETED,
    ]


def test_a_rejection_records_the_providers_reason(booking: Booking) -> None:
    booking.perform(Action.REJECT, booking.provider.user, NOW, note="Away  that week")

    assert booking.status is BookingStatus.REJECTED
    assert booking.events[-1].party is Party.PROVIDER
    assert booking.events[-1].note == "Away that week"


@pytest.mark.parametrize("action", [Action.ACCEPT, Action.REJECT, Action.START, Action.COMPLETE])
def test_only_the_provider_moves_a_booking_on(booking: Booking, action: Action) -> None:
    with pytest.raises(PermissionDeniedError):
        booking.perform(action, booking.customer, NOW)


@pytest.mark.parametrize(
    ("done", "action"),
    [
        ([], Action.START),  # not accepted yet
        ([], Action.COMPLETE),
        ([Action.ACCEPT], Action.ACCEPT),
        ([Action.ACCEPT, Action.START], Action.CANCEL),  # too late to cancel
        ([Action.REJECT], Action.ACCEPT),
    ],
)
def test_a_booking_moves_only_along_its_lifecycle(
    booking: Booking, done: list[Action], action: Action
) -> None:
    provider = booking.provider.user
    for step in done:
        booking.perform(step, provider, NOW)

    with pytest.raises(ConflictError):
        booking.perform(action, provider, NOW)


@pytest.mark.parametrize("who", ["customer", "provider", "admin"])
def test_anyone_involved_can_cancel_before_the_work_starts(booking: Booking, who: str) -> None:
    admin = person(3, "Platform Admin", "9000000001")
    admin.grant_admin()
    actor = {"customer": booking.customer, "provider": booking.provider.user, "admin": admin}[who]
    booking.perform(Action.ACCEPT, booking.provider.user, NOW)

    booking.perform(Action.CANCEL, actor, NOW)

    assert booking.status is BookingStatus.CANCELLED
    assert booking.events[-1].party == who


def test_each_person_is_offered_only_what_they_can_do(booking: Booking) -> None:
    stranger = person(4, "Someone Else", "9123456789")

    assert booking.actions_for(booking.provider.user) == [
        Action.ACCEPT,
        Action.REJECT,
        Action.CANCEL,
    ]
    assert booking.actions_for(booking.customer) == [Action.CANCEL]
    assert booking.actions_for(stranger) == []
