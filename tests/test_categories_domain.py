import pytest

from backend.core.errors import InvalidInputError
from backend.modules.categories.domain import (
    Category,
    CategoryDetails,
    CommissionRate,
    slugify,
)


def details(name: str, commission_bps: int | None = None) -> CategoryDetails:
    return CategoryDetails.create(name=name, description="", commission_bps=commission_bps)


def home_repair() -> Category:
    return Category(details("Home Maintenance & Repair"), sort_order=1)


def test_slug_is_made_from_the_name() -> None:
    assert slugify("Home Maintenance & Repair") == "home-maintenance-repair"


def test_name_without_letters_or_numbers_is_refused() -> None:
    with pytest.raises(InvalidInputError):
        details("& & &")


@pytest.mark.parametrize("basis_points", [-1, 5001])
def test_commission_must_be_between_zero_and_fifty_percent(basis_points: int) -> None:
    with pytest.raises(InvalidInputError):
        CommissionRate(basis_points)


def test_subcategories_are_numbered_in_the_order_they_are_added() -> None:
    category = home_repair()

    category.add_subcategory(details("Electricians"))
    plumbers = category.add_subcategory(details("Plumbers"))

    assert [sub.name for sub in category.subcategories] == ["Electricians", "Plumbers"]
    assert plumbers.sort_order == 2


def test_a_subcategory_cannot_have_subcategories() -> None:
    electricians = home_repair().add_subcategory(details("Electricians"))

    with pytest.raises(InvalidInputError):
        electricians.add_subcategory(details("Wiring"))


def test_disabling_a_category_hides_its_subcategories_too() -> None:
    category = home_repair()
    electricians = category.add_subcategory(details("Electricians"))

    category.deactivate()

    assert not electricians.is_visible
    category.activate()
    assert electricians.is_visible
