"""Pricing models: how each one counts what a customer books. Plain Python.

A new model, such as weekly pricing, is one new strategy class added to STRATEGIES;
no listing or booking code changes."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from typing import ClassVar

from backend.core.errors import InvalidInputError
from backend.core.money import rupees


class PricingModel(StrEnum):
    HOURLY = "hourly"
    DAILY = "daily"
    FIXED = "fixed"


@dataclass(frozen=True)
class BookingLimits:
    """How many units a customer may book at once."""

    min_units: int
    max_units: int

    def allows(self, units: int) -> bool:
        return self.min_units <= units <= self.max_units


class PricingStrategy(ABC):
    max_units: ClassVar[int]
    unit_names: ClassVar[tuple[str, str]]  # singular and plural
    # Whole-day bookings need every day to be a working day, not one stretch of hours.
    books_whole_days: ClassVar[bool] = False

    def booking_limits(self, min_units: int, max_units: int) -> BookingLimits:
        most = self.max_units
        if not 1 <= min_units <= most:
            raise InvalidInputError(f"Enter a minimum between 1 and {most}.", field="min_units")
        if not min_units <= max_units <= most:
            raise InvalidInputError(
                f"Enter a maximum between {min_units} and {most}.", field="max_units"
            )
        return BookingLimits(min_units, max_units)

    def job_duration(self, minutes: int | None) -> int | None:
        """Only fixed-price jobs have a set length; other bookings last as long as booked."""
        return None

    @abstractmethod
    def duration(self, units: int, job_minutes: int | None) -> timedelta:
        """How long a booking of this many units lasts."""

    def units_text(self, units: int) -> str:
        singular, plural = self.unit_names
        return f"{units} {singular if units == 1 else plural}"

    def limits_message(self, limits: BookingLimits) -> str:
        if limits.min_units == limits.max_units:
            return f"Book {self.units_text(limits.min_units)}."
        return f"Book between {limits.min_units} and {self.units_text(limits.max_units)}."

    def base_label(self, units: int, unit_price_paise: int) -> str:
        """How the base price line reads, such as "12 hours × ₹150"."""
        return f"{self.units_text(units)} × {rupees(unit_price_paise)}"


class HourlyPricing(PricingStrategy):
    max_units = 24
    unit_names = ("hour", "hours")

    def duration(self, units: int, job_minutes: int | None) -> timedelta:
        return timedelta(hours=units)


class DailyPricing(PricingStrategy):
    max_units = 30
    unit_names = ("day", "days")
    books_whole_days = True

    def duration(self, units: int, job_minutes: int | None) -> timedelta:
        return timedelta(days=units)


class FixedPricing(PricingStrategy):
    """One clearly defined job at a set price."""

    max_units = 1
    unit_names = ("job", "jobs")

    def booking_limits(self, min_units: int, max_units: int) -> BookingLimits:
        return BookingLimits(1, 1)

    def job_duration(self, minutes: int | None) -> int | None:
        if minutes is None or not 15 <= minutes <= 24 * 60:
            raise InvalidInputError(
                "Enter how long the job takes, between 15 minutes and 24 hours.",
                field="duration_minutes",
            )
        return minutes

    def duration(self, units: int, job_minutes: int | None) -> timedelta:
        assert job_minutes is not None, "a fixed-price listing always has a job duration"
        return timedelta(minutes=job_minutes)

    def base_label(self, units: int, unit_price_paise: int) -> str:
        return "Fixed-price job"


STRATEGIES: dict[PricingModel, PricingStrategy] = {
    PricingModel.HOURLY: HourlyPricing(),
    PricingModel.DAILY: DailyPricing(),
    PricingModel.FIXED: FixedPricing(),
}


def strategy_for(model: PricingModel) -> PricingStrategy:
    return STRATEGIES[model]
