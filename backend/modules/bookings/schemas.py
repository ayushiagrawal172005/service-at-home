"""Request and response bodies of the booking endpoints. Amounts are whole paise."""

from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict

from backend.modules.bookings.domain import Action, Booking, BookingStatus, Party
from backend.modules.listings.schemas import ProviderSummary
from backend.modules.pricing.schemas import PriceLineView
from backend.modules.pricing.strategies import PricingModel
from backend.modules.users.domain import User


class BookingRequest(BaseModel):
    listing_id: int
    starts_at: AwareDatetime
    units: int = 1
    address_id: int
    notes: str = ""


class ActionRequest(BaseModel):
    reason: str = ""


class BookingEventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status: BookingStatus | None
    to_status: BookingStatus
    party: Party
    note: str
    at: AwareDatetime


class BookingView(BaseModel):
    """A booking as one person sees it: `viewer` is who they are to it. Only the provider
    and administrators see the provider's earning; `actions` are what they can do now."""

    id: int
    status: BookingStatus
    listing_id: int
    service_title: str
    pricing_model: PricingModel
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    units: int
    unit_price_paise: int
    price_lines: list[PriceLineView]
    total_paise: int
    provider_earning_paise: int | None
    address_text: str
    notes: str
    customer_name: str
    provider: ProviderSummary
    events: list[BookingEventView]
    actions: list[Action]
    viewer: Party

    @classmethod
    def of(cls, booking: Booking, viewer: User) -> Self:
        party = booking.party_of(viewer)
        assert party is not None  # outsiders never reach a view
        return cls(
            id=booking.id,
            status=booking.status,
            listing_id=booking.listing.id,
            service_title=booking.service_title,
            pricing_model=booking.pricing_model,
            starts_at=booking.starts_at,
            ends_at=booking.ends_at,
            units=booking.units,
            unit_price_paise=booking.unit_price_paise,
            price_lines=[PriceLineView.model_validate(line) for line in booking.price_lines],
            total_paise=booking.total_paise,
            provider_earning_paise=(
                None if party is Party.CUSTOMER else booking.provider_earning_paise
            ),
            address_text=booking.address_text,
            notes=booking.notes,
            customer_name=booking.customer.full_name,
            provider=ProviderSummary.model_validate(booking.provider),
            events=[BookingEventView.model_validate(event) for event in booking.events],
            actions=booking.actions_for(viewer),
            viewer=party,
        )
