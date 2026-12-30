from datetime import UTC, datetime, timedelta

import pytest

from backend.core.errors import InvalidInputError
from backend.core.money import rupees, share_of
from backend.modules.categories.domain import Category, CategoryDetails
from backend.modules.listings.domain import Listing, ListingDetails
from backend.modules.pricing.strategies import BookingLimits, PricingModel, strategy_for
from tests.test_listings_domain import verified_provider

START = datetime(2026, 12, 20, 4, 30, tzinfo=UTC)


def category(commission_bps: int | None = None, parent: Category | None = None) -> Category:
    details = CategoryDetails.create(
        name="Home nurses", description="", commission_bps=commission_bps
    )
    return Category(details, 1, parent=parent)


def listing(
    model: PricingModel,
    price_paise: int,
    *,
    min_units: int = 1,
    max_units: int = 1,
    duration_minutes: int | None = None,
    commission_bps: int | None = None,
) -> Listing:
    details = ListingDetails.create(
        title="Home nurse visit",
        description="Care at home by a registered nurse, with vitals and medicines.",
        pricing_model=model,
        price_paise=price_paise,
        min_units=min_units,
        max_units=max_units,
        duration_minutes=duration_minutes,
        city="Jaipur",
    )
    return Listing(verified_provider(), category(commission_bps), details)


@pytest.mark.parametrize(
    ("model", "price_paise", "units", "label", "total_paise", "lasts"),
    [
        # PRD 6.2: a nurse for 12 hours at ₹150 an hour costs ₹1,800.
        (PricingModel.HOURLY, 150_00, 12, "12 hours × ₹150", 1_800_00, timedelta(hours=12)),
        # A photographer for 2 days at ₹8,000 a day costs ₹16,000.
        (PricingModel.DAILY, 8_000_00, 2, "2 days × ₹8,000", 16_000_00, timedelta(days=2)),
        (PricingModel.FIXED, 499_00, 1, "Fixed-price job", 499_00, timedelta(minutes=90)),
    ],
)
def test_the_prd_examples_are_priced_as_written(
    model: PricingModel,
    price_paise: int,
    units: int,
    label: str,
    total_paise: int,
    lasts: timedelta,
) -> None:
    offer = listing(model, price_paise, max_units=12, duration_minutes=90)

    quote = offer.quote(START, units)

    assert [(line.label, line.amount_paise) for line in quote.lines] == [(label, total_paise)]
    assert quote.total_paise == total_paise
    assert quote.ends_at - quote.starts_at == lasts


def test_commission_and_provider_earning_follow_the_prd_example() -> None:
    # PRD 6.4: on a ₹2,000 booking at 10%, the platform keeps ₹200 and the provider ₹1,800.
    quote = listing(PricingModel.HOURLY, 1_000_00, max_units=4).quote(START, 2)

    assert quote.commission_bps == 1000
    assert quote.commission_paise == 200_00
    assert quote.provider_earning_paise == 1_800_00


def test_an_odd_rate_is_rounded_to_the_nearest_paisa() -> None:
    quote = listing(PricingModel.FIXED, 999_00, duration_minutes=60, commission_bps=1250).quote(
        START, 1
    )

    assert quote.commission_paise == 124_88  # 12.5% of ₹999 is ₹124.875
    assert quote.provider_earning_paise == 874_12


@pytest.mark.parametrize("units", [7, 13])
def test_units_outside_the_listing_limits_are_refused(units: int) -> None:
    shift = listing(PricingModel.HOURLY, 150_00, min_units=8, max_units=12)

    with pytest.raises(InvalidInputError) as problem:
        shift.quote(START, units)

    assert problem.value.field == "units"
    assert problem.value.message == "Book between 8 and 12 hours."


def test_a_fixed_price_job_is_booked_once() -> None:
    job = listing(PricingModel.FIXED, 499_00, duration_minutes=60)

    with pytest.raises(InvalidInputError, match=r"^Book 1 job\.$"):
        job.quote(START, 2)


def test_commission_falls_back_to_the_parent_then_the_platform_default() -> None:
    parent = category(commission_bps=1500)

    assert category(commission_bps=500, parent=parent).effective_commission().basis_points == 500
    assert category(parent=parent).effective_commission().basis_points == 1500
    assert category().effective_commission().basis_points == 1000


def test_hourly_limits_are_kept_as_given() -> None:
    limits = strategy_for(PricingModel.HOURLY).booking_limits(4, 12)

    assert limits.allows(4)
    assert limits.allows(12)
    assert not limits.allows(3)
    assert not limits.allows(13)


def test_a_fixed_price_job_is_always_one_unit() -> None:
    assert strategy_for(PricingModel.FIXED).booking_limits(3, 9) == BookingLimits(1, 1)


@pytest.mark.parametrize(
    ("model", "min_units", "max_units", "field"),
    [
        (PricingModel.HOURLY, 0, 4, "min_units"),
        (PricingModel.HOURLY, 6, 4, "max_units"),
        (PricingModel.HOURLY, 1, 25, "max_units"),
        (PricingModel.DAILY, 1, 31, "max_units"),
    ],
)
def test_limits_outside_what_makes_sense_are_refused(
    model: PricingModel, min_units: int, max_units: int, field: str
) -> None:
    with pytest.raises(InvalidInputError) as problem:
        strategy_for(model).booking_limits(min_units, max_units)

    assert problem.value.field == field


@pytest.mark.parametrize(
    ("paise", "text"),
    [(0, "₹0"), (499_00, "₹499"), (499_50, "₹499.50"), (1_23_456_00, "₹1,23,456")],
)
def test_rupees_are_grouped_the_indian_way(paise: int, text: str) -> None:
    assert rupees(paise) == text


def test_a_half_paisa_share_rounds_up() -> None:
    assert share_of(5, 1000) == 1  # 10% of 5 paise is half a paisa
    assert share_of(4, 1000) == 0
