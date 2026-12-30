"""Maps bookings and their history to tables."""

from enum import StrEnum

from sqlalchemy import JSON, Column, Enum, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from backend.core.database import UtcDateTime, mapper_registry, timestamp_columns
from backend.modules.bookings.domain import Booking, BookingEvent, BookingStatus, Party
from backend.modules.listings.domain import Listing
from backend.modules.pricing.strategies import PricingModel
from backend.modules.providers.domain import ProviderProfile
from backend.modules.users.domain import User


def stored_as_text(choices: type[StrEnum]) -> Enum:
    return Enum(
        choices,
        native_enum=False,
        length=20,
        values_callable=lambda members: [member.value for member in members],
    )


bookings_table = Table(
    "bookings",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("customer_id", ForeignKey("users.id"), nullable=False, index=True),
    Column("provider_id", ForeignKey("provider_profiles.id"), nullable=False, index=True),
    Column("listing_id", ForeignKey("listings.id"), nullable=False),
    Column("status", stored_as_text(BookingStatus), nullable=False),
    Column("starts_at", UtcDateTime, nullable=False),
    Column("ends_at", UtcDateTime, nullable=False),
    Column("service_title", String(100), nullable=False),
    Column("pricing_model", stored_as_text(PricingModel), nullable=False),
    Column("units", Integer, nullable=False),
    Column("unit_price_paise", Integer, nullable=False),
    Column("price_lines", JSON, nullable=False),
    Column("total_paise", Integer, nullable=False),
    Column("commission_bps", Integer, nullable=False),
    Column("commission_paise", Integer, nullable=False),
    Column("provider_earning_paise", Integer, nullable=False),
    Column("address_text", String(300), nullable=False),
    Column("notes", String(500), nullable=False),
    *timestamp_columns(),
)

booking_events_table = Table(
    "booking_events",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("booking_id", ForeignKey("bookings.id"), nullable=False, index=True),
    Column("from_status", stored_as_text(BookingStatus), nullable=True),
    Column("to_status", stored_as_text(BookingStatus), nullable=False),
    Column("actor_id", ForeignKey("users.id"), nullable=False),
    Column("party", stored_as_text(Party), nullable=False),
    Column("note", String(300), nullable=False),
    Column("at", UtcDateTime, nullable=False),
    *timestamp_columns(),
)

mapper_registry.map_imperatively(BookingEvent, booking_events_table)
mapper_registry.map_imperatively(
    Booking,
    bookings_table,
    properties={
        "customer": relationship(User, lazy="joined"),
        "provider": relationship(ProviderProfile, lazy="joined"),
        "listing": relationship(Listing, lazy="joined"),
        "events": relationship(
            BookingEvent,
            cascade="all, delete-orphan",
            lazy="selectin",
            order_by=booking_events_table.c.id,
        ),
    },
)
