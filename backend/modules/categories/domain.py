"""The catalogue of services: categories and their subcategories. Plain Python."""

import re
from dataclasses import dataclass

from backend.core.errors import InvalidInputError
from backend.core.text import clean_text


class CommissionRate:
    """The platform's share of a booking, in basis points (100 = 1%)."""

    MAX_BASIS_POINTS = 5000
    PLATFORM_DEFAULT_BASIS_POINTS = 1000  # 10%, for categories without their own rate

    def __init__(self, basis_points: int) -> None:
        if not 0 <= basis_points <= self.MAX_BASIS_POINTS:
            raise InvalidInputError(
                "Commission must be between 0% and 50%.", field="commission_bps"
            )
        self.basis_points = basis_points


def slugify(name: str) -> str:
    """The name as it appears in web addresses, such as `home-maintenance-repair`."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


@dataclass(frozen=True)
class CategoryDetails:
    """What an admin enters for a category."""

    name: str
    description: str
    commission: CommissionRate | None

    @classmethod
    def create(
        cls, *, name: str, description: str, commission_bps: int | None
    ) -> "CategoryDetails":
        clean_name = clean_text(name, "name", max_length=60)
        if not slugify(clean_name):
            raise InvalidInputError("Use letters or numbers in the name.", field="name")
        return cls(
            name=clean_name,
            description=clean_text(description, "description", max_length=300, min_length=0),
            commission=None if commission_bps is None else CommissionRate(commission_bps),
        )


class Category:
    """A kind of service. Two levels: a category, such as Home Maintenance & Repair,
    holds subcategories, such as Electricians."""

    id: int

    def __init__(
        self, details: CategoryDetails, sort_order: int, parent: "Category | None" = None
    ) -> None:
        self.parent = parent
        self.subcategories: list[Category] = []
        self.sort_order = sort_order
        self.is_active = True
        self.update(details)

    @property
    def is_visible(self) -> bool:
        """Customers see a category only when it and its parent are both active."""
        return self.is_active and (self.parent is None or self.parent.is_active)

    def add_subcategory(self, details: CategoryDetails) -> "Category":
        if self.parent is not None:
            raise InvalidInputError(
                "A subcategory cannot have subcategories of its own.", field="parent_id"
            )
        subcategory = Category(details, sort_order=len(self.subcategories) + 1, parent=self)
        if subcategory not in self.subcategories:  # once mapped, setting the parent adds it
            self.subcategories.append(subcategory)
        return subcategory

    def update(self, details: CategoryDetails) -> None:
        self.name = details.name
        self.slug = slugify(details.name)
        self.description = details.description
        self.commission_bps = details.commission.basis_points if details.commission else None

    def effective_commission(self) -> CommissionRate:
        """Its own rate, else its parent category's, else the platform default (PRD 6.4)."""
        if self.commission_bps is not None:
            return CommissionRate(self.commission_bps)
        if self.parent is not None:
            return self.parent.effective_commission()
        return CommissionRate(CommissionRate.PLATFORM_DEFAULT_BASIS_POINTS)

    def move_to(self, sort_order: int) -> None:
        if not 0 <= sort_order <= 999:
            raise InvalidInputError("Use a position between 0 and 999.", field="sort_order")
        self.sort_order = sort_order

    def activate(self) -> None:
        self.is_active = True

    def deactivate(self) -> None:
        """Hides the category from customers; bookings already made keep their history."""
        self.is_active = False
