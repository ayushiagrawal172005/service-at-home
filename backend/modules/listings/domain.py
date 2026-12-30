"""Services that providers offer, and how customers search for them. Plain Python."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import ClassVar

from backend.core.errors import InvalidInputError
from backend.core.text import clean_text
from backend.modules.categories.domain import Category
from backend.modules.pricing.quote import PriceLine, PriceQuote
from backend.modules.pricing.strategies import BookingLimits, PricingModel, strategy_for
from backend.modules.providers.domain import ProviderProfile
from backend.modules.users.domain import User

MAX_PRICE_PAISE = 10_00_000 * 100  # ₹10 lakh


@dataclass(frozen=True)
class ListingDetails:
    """What a provider enters for one of their services."""

    title: str
    description: str
    pricing_model: PricingModel
    price_paise: int
    limits: BookingLimits
    duration_minutes: int | None
    city: str

    @classmethod
    def create(
        cls,
        *,
        title: str,
        description: str,
        pricing_model: PricingModel,
        price_paise: int,
        min_units: int,
        max_units: int,
        duration_minutes: int | None,
        city: str,
    ) -> "ListingDetails":
        if not 100 <= price_paise <= MAX_PRICE_PAISE:
            raise InvalidInputError("Enter a price between ₹1 and ₹10,00,000.", field="price_paise")
        strategy = strategy_for(pricing_model)
        return cls(
            title=clean_text(title, "title", max_length=100, min_length=5),
            description=clean_text(description, "description", max_length=2000, min_length=20),
            pricing_model=pricing_model,
            price_paise=price_paise,
            limits=strategy.booking_limits(min_units, max_units),
            duration_minutes=strategy.job_duration(duration_minutes),
            city=clean_text(city, "city", max_length=60),
        )


class Listing:
    """One service a provider offers, such as "Home nurse — 12-hour shift"."""

    id: int

    def __init__(self, provider: ProviderProfile, category: Category, details: ListingDetails):
        self.provider = provider
        self.is_active = True
        self.update(category, details)

    @property
    def limits(self) -> BookingLimits:
        return BookingLimits(self.min_units, self.max_units)

    @property
    def is_visible(self) -> bool:
        """Customers see a listing only while it, its provider and its category are all live."""
        return self.is_active and self.provider.is_bookable and self.category.is_visible

    def is_owned_by(self, user: User) -> bool:
        return self.provider.user.id == user.id

    def update(self, category: Category, details: ListingDetails) -> None:
        if not category.is_visible:
            raise InvalidInputError(
                "This category is not offered right now. Choose another.", field="category_id"
            )
        self.category = category
        self.title = details.title
        self.description = details.description
        self.pricing_model = details.pricing_model
        self.price_paise = details.price_paise
        self.min_units = details.limits.min_units
        self.max_units = details.limits.max_units
        self.duration_minutes = details.duration_minutes
        self.city = details.city

    def quote(self, starts_at: datetime, units: int) -> PriceQuote:
        """The full price of booking this many hours, days or jobs from `starts_at`."""
        strategy = strategy_for(self.pricing_model)
        if not self.limits.allows(units):
            raise InvalidInputError(strategy.limits_message(self.limits), field="units")
        base = PriceLine(strategy.base_label(units, self.price_paise), units * self.price_paise)
        return PriceQuote(
            units=units,
            unit_price_paise=self.price_paise,
            lines=(base,),
            commission_bps=self.category.effective_commission().basis_points,
            starts_at=starts_at,
            ends_at=starts_at + strategy.duration(units, self.duration_minutes),
        )

    def activate(self) -> None:
        self.is_active = True

    def deactivate(self) -> None:
        """Listings are never deleted: past bookings still refer to them."""
        self.is_active = False


class SortOrder(StrEnum):
    RECOMMENDED = "recommended"
    PRICE_LOW = "price_low"
    PRICE_HIGH = "price_high"
    EXPERIENCE = "experience"
    NEWEST = "newest"


@dataclass(frozen=True)
class SearchCriteria:
    """What a customer is looking for. Empty values mean "any"."""

    PAGE_SIZE: ClassVar[int] = 20

    keyword: str = ""
    category_slug: str = ""
    city: str = ""
    min_price_paise: int | None = None
    max_price_paise: int | None = None
    pricing_model: PricingModel | None = None
    provider_id: int | None = None
    sort: SortOrder = SortOrder.RECOMMENDED
    page: int = 1

    def __post_init__(self) -> None:
        if self.page < 1:
            raise InvalidInputError("Pages start at 1.", field="page")
        low, high = self.min_price_paise, self.max_price_paise
        if (low is not None and low < 0) or (high is not None and high < 0):
            raise InvalidInputError("Prices cannot be negative.", field="min_price_paise")
        if low is not None and high is not None and low > high:
            raise InvalidInputError(
                "The maximum price must be at least the minimum.", field="max_price_paise"
            )
