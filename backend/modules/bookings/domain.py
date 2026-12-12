"""Bookings and their lifecycle (PRD 5). Plain Python.

A booking changes status only through `Booking.perform`, which follows the TRANSITIONS table
and records who did what. Payment statuses are new rows in the table when payments arrive."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any

from backend.core.errors import (
    ConflictError,
    InvalidInputError,
    NotFoundError,
    PermissionDeniedError,
)
from backend.core.text import clean_text
from backend.modules.availability.domain import TimeSlot
from backend.modules.listings.domain import Listing
from backend.modules.pricing.quote import PriceQuote
from backend.modules.users.domain import Address, User

NOT_FOUND = "This booking was not found."


class BookingStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

    @property
    def text(self) -> str:
        return self.value.replace("_", " ")


class Party(StrEnum):
    """Who someone is to a booking."""

    CUSTOMER = "customer"
    PROVIDER = "provider"
    ADMIN = "admin"


class Action(StrEnum):
    ACCEPT = "accept"
    REJECT = "reject"
    START = "start"
    COMPLETE = "complete"
    CANCEL = "cancel"


@dataclass(frozen=True)
class Transition:
    sources: frozenset[BookingStatus]
    target: BookingStatus
    allowed: frozenset[Party]
    done: str  # "accepted", for messages


_PROVIDER = frozenset({Party.PROVIDER})
TRANSITIONS = {
    Action.ACCEPT: Transition(
        frozenset({BookingStatus.PENDING}), BookingStatus.ACCEPTED, _PROVIDER, "accepted"
    ),
    Action.REJECT: Transition(
        frozenset({BookingStatus.PENDING}), BookingStatus.REJECTED, _PROVIDER, "rejected"
    ),
    Action.START: Transition(
        frozenset({BookingStatus.ACCEPTED}), BookingStatus.IN_PROGRESS, _PROVIDER, "started"
    ),
    Action.COMPLETE: Transition(
        frozenset({BookingStatus.IN_PROGRESS}), BookingStatus.COMPLETED, _PROVIDER, "completed"
    ),
    Action.CANCEL: Transition(
        frozenset({BookingStatus.PENDING, BookingStatus.ACCEPTED}),
        BookingStatus.CANCELLED,
        frozenset(Party),
        "cancelled",
    ),
}

# The provider's time is taken only by these; pending requests may overlap until one is accepted.
BUSY_STATUSES = (BookingStatus.ACCEPTED, BookingStatus.IN_PROGRESS)


class BookingEvent:
    """One step of a booking's history. Never changed once written."""

    def __init__(
        self,
        from_status: BookingStatus | None,
        to_status: BookingStatus,
        actor: User,
        party: Party,
        note: str,
        at: datetime,
    ) -> None:
        self.from_status = from_status
        self.to_status = to_status
        self.actor_id = actor.id
        self.party = party
        self.note = note
        self.at = at


class Booking:
    """A customer's request for one listing at one time, and everything that follows."""

    id: int

    def __init__(
        self,
        customer: User,
        listing: Listing,
        quote: PriceQuote,
        address: Address,
        notes: str,
        now: datetime,
    ) -> None:
        self.customer = customer
        self.provider = listing.provider
        self.listing = listing
        # Copies, so later changes to the listing or address never change this booking.
        self.service_title = listing.title
        self.pricing_model = listing.pricing_model
        self.starts_at = quote.starts_at
        self.ends_at = quote.ends_at
        self.units = quote.units
        self.unit_price_paise = quote.unit_price_paise
        self.price_lines: list[dict[str, Any]] = [
            {"label": line.label, "amount_paise": line.amount_paise} for line in quote.lines
        ]
        self.total_paise = quote.total_paise
        self.commission_bps = quote.commission_bps
        self.commission_paise = quote.commission_paise
        self.provider_earning_paise = quote.provider_earning_paise
        self.address_text = address.one_line()
        self.notes = clean_text(notes, "notes", max_length=500, min_length=0)
        self.status = BookingStatus.PENDING
        self.events = [BookingEvent(None, BookingStatus.PENDING, customer, Party.CUSTOMER, "", now)]

    @classmethod
    def request(
        cls,
        *,
        customer: User,
        listing: Listing,
        quote: PriceQuote,
        address: Address,
        notes: str,
        now: datetime,
    ) -> "Booking":
        """The only way a booking begins: as a pending request from a customer."""
        if not listing.is_visible:
            raise NotFoundError("This service was not found.")
        if listing.is_owned_by(customer):
            raise InvalidInputError("You cannot book your own service.", field="listing_id")
        return cls(customer, listing, quote, address, notes, now)

    @property
    def slot(self) -> TimeSlot:
        return TimeSlot(self.starts_at, self.ends_at)

    def party_of(self, user: User) -> Party | None:
        if user.id == self.customer.id:
            return Party.CUSTOMER
        if user.id == self.provider.user.id:
            return Party.PROVIDER
        return Party.ADMIN if user.is_admin else None

    def actions_for(self, user: User) -> list[Action]:
        """What this person can do to the booking now, so screens offer only those."""
        party = self.party_of(user)
        return [
            action
            for action, transition in TRANSITIONS.items()
            if party in transition.allowed and self.status in transition.sources
        ]

    def perform(self, action: Action, by: User, now: datetime, note: str = "") -> None:
        """Moves the booking on, if the table allows it from here and for this person."""
        transition = TRANSITIONS[action]
        party = self.party_of(by)
        if party not in transition.allowed:
            raise PermissionDeniedError(f"Only the provider can {action} this booking.")
        if self.status not in transition.sources:
            raise ConflictError(
                f"This booking is {self.status.text}, so it cannot be {transition.done}."
            )
        clean_note = clean_text(note, "reason", max_length=300, min_length=0)
        self.events.append(BookingEvent(self.status, transition.target, by, party, clean_note, now))
        self.status = transition.target
