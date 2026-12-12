import pytest

from backend.core.errors import InvalidInputError
from backend.modules.categories.domain import Category, CategoryDetails
from backend.modules.listings.domain import (
    BookingLimits,
    Listing,
    ListingDetails,
    PricingModel,
    SearchCriteria,
)
from backend.modules.providers.domain import ProviderDetails, ProviderProfile
from backend.modules.users.domain import AccountDetails, User

FAN_INSTALLATION = {
    "title": "Ceiling fan installation",
    "description": "Fitting a new ceiling fan, including wiring checks.",
    "pricing_model": PricingModel.FIXED,
    "price_paise": 49900,
    "min_units": 1,
    "max_units": 1,
    "duration_minutes": 60,
    "city": "Jaipur",
}


def details(**changes: object) -> ListingDetails:
    return ListingDetails.create(**(FAN_INSTALLATION | changes))  # type: ignore[arg-type]


def verified_provider() -> ProviderProfile:
    account = AccountDetails.create(
        full_name="Ravi Kumar", email="ravi@example.com", phone="9876543210", city="Jaipur"
    )
    provider = ProviderProfile(
        User(account, password_hash="hash"),
        ProviderDetails.create(
            display_name="Ravi Electricals",
            title="Licensed electrician",
            bio="Wiring, fittings and repairs for homes and shops.",
            years_experience=8,
            city="Jaipur",
        ),
    )
    provider.approve()
    return provider


def category(name: str = "Electricians") -> Category:
    return Category(CategoryDetails.create(name=name, description="", commission_bps=None), 1)


def test_hourly_limits_are_kept_as_given() -> None:
    limits = BookingLimits.create(PricingModel.HOURLY, 4, 12)

    assert limits.allows(4)
    assert limits.allows(12)
    assert not limits.allows(3)
    assert not limits.allows(13)


def test_a_fixed_price_job_is_always_one_unit() -> None:
    assert BookingLimits.create(PricingModel.FIXED, 3, 9) == BookingLimits(1, 1)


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
        BookingLimits.create(model, min_units, max_units)

    assert problem.value.field == field


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"price_paise": 99}, "price_paise"),
        ({"duration_minutes": None}, "duration_minutes"),
        ({"title": "Fan"}, "title"),
        ({"description": "Too short"}, "description"),
    ],
)
def test_listing_details_are_checked(changes: dict[str, object], field: str) -> None:
    with pytest.raises(InvalidInputError) as problem:
        details(**changes)

    assert problem.value.field == field


def test_hourly_and_daily_listings_have_no_fixed_duration() -> None:
    hourly = details(pricing_model=PricingModel.HOURLY, min_units=2, max_units=8)

    assert hourly.duration_minutes is None


def test_a_listing_is_visible_while_it_its_provider_and_category_are_live() -> None:
    electricians = category()
    listing = Listing(verified_provider(), electricians, details())
    assert listing.is_visible

    electricians.deactivate()

    assert not listing.is_visible


def test_a_paused_listing_is_not_visible() -> None:
    listing = Listing(verified_provider(), category(), details())

    listing.deactivate()

    assert not listing.is_visible


def test_a_listing_cannot_be_put_in_a_disabled_category() -> None:
    disabled = category()
    disabled.deactivate()

    with pytest.raises(InvalidInputError) as problem:
        Listing(verified_provider(), disabled, details())

    assert problem.value.field == "category_id"


def test_search_refuses_a_price_range_the_wrong_way_round() -> None:
    with pytest.raises(InvalidInputError) as problem:
        SearchCriteria(min_price_paise=50000, max_price_paise=10000)

    assert problem.value.field == "max_price_paise"
