"""When providers work, and whether a booking fits. Plain Python.

India has one time zone and no daylight saving, so working hours are kept as Indian
wall-clock times ("Monday 09:00 to 18:00"); moments, such as blocked periods, are kept in UTC.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from backend.core.errors import InvalidInputError
from backend.core.text import clean_text

IST = timezone(timedelta(hours=5, minutes=30), "IST")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


@dataclass(frozen=True)
class TimeSlot:
    """A stretch of time between two moments."""

    starts_at: datetime
    ends_at: datetime

    def __post_init__(self) -> None:
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise InvalidInputError("Give times with their time zone.", field="starts_at")
        if self.ends_at <= self.starts_at:
            raise InvalidInputError("The end must be after the start.", field="ends_at")

    @property
    def duration(self) -> timedelta:
        return self.ends_at - self.starts_at

    def overlaps(self, other: "TimeSlot") -> bool:
        """Back-to-back slots, where one ends as the other starts, do not overlap."""
        return self.starts_at < other.ends_at and other.starts_at < self.ends_at

    def contains(self, other: "TimeSlot") -> bool:
        return self.starts_at <= other.starts_at and other.ends_at <= self.ends_at


class WorkingHours:
    """One stretch of work on a weekday, in Indian time. A stretch that ends at or before
    its start runs past midnight, like a night shift from 20:00 to 08:00."""

    def __init__(self, weekday: int, starts: time, ends: time) -> None:
        if not 0 <= weekday <= 6:
            raise InvalidInputError("Weekdays run from 0 (Monday) to 6 (Sunday).", field="hours")
        self.weekday = weekday
        self.starts = starts
        self.ends = ends

    def on(self, day: date) -> TimeSlot:
        starts_at = datetime.combine(day, self.starts, IST)
        ends_at = datetime.combine(day, self.ends, IST)
        if ends_at <= starts_at:
            ends_at += timedelta(days=1)
        return TimeSlot(starts_at, ends_at)


@dataclass(frozen=True)
class AvailabilityPolicy:
    """How soon, and how far ahead, customers may book."""

    min_notice_hours: int = 2
    max_advance_days: int = 90

    def __post_init__(self) -> None:
        if not 0 <= self.min_notice_hours <= 7 * 24:
            raise InvalidInputError(
                "Notice must be between 0 and 168 hours.", field="min_notice_hours"
            )
        if not 1 <= self.max_advance_days <= 365:
            raise InvalidInputError(
                "Advance booking must be between 1 and 365 days.", field="max_advance_days"
            )

    def problem_with(self, slot: TimeSlot, now: datetime) -> str | None:
        """Why a booking cannot start then, or None when it can."""
        if slot.starts_at < now + timedelta(hours=self.min_notice_hours):
            return f"Book at least {self.min_notice_hours} hours ahead."
        if slot.starts_at > now + timedelta(days=self.max_advance_days):
            return f"Bookings open {self.max_advance_days} days ahead."
        return None


class WeeklySchedule:
    """A provider's working hours and booking policy."""

    id: int

    def __init__(self, provider_id: int) -> None:
        self.provider_id = provider_id
        self.hours: list[WorkingHours] = []
        self.set_policy(AvailabilityPolicy())

    @property
    def policy(self) -> AvailabilityPolicy:
        return AvailabilityPolicy(self.min_notice_hours, self.max_advance_days)

    @property
    def has_hours(self) -> bool:
        return bool(self.hours)

    def set_hours(self, hours: Iterable[WorkingHours]) -> None:
        """Replaces the whole week."""
        self.hours = sorted(hours, key=lambda stretch: (stretch.weekday, stretch.starts))

    def set_policy(self, policy: AvailabilityPolicy) -> None:
        self.min_notice_hours = policy.min_notice_hours
        self.max_advance_days = policy.max_advance_days

    def covers(self, slot: TimeSlot) -> bool:
        """True when one stretch of work holds the whole slot. A stretch that started the
        day before, such as a night shift, counts too."""
        first_day = slot.starts_at.astimezone(IST).date()
        for day in (first_day - timedelta(days=1), first_day):
            for stretch in self.hours:
                if stretch.weekday == day.weekday() and stretch.on(day).contains(slot):
                    return True
        return False

    def works_every_day_of(self, slot: TimeSlot) -> bool:
        """For bookings by the day: the provider works on each day the slot touches."""
        first_day = slot.starts_at.astimezone(IST).date()
        last_day = (slot.ends_at - timedelta(microseconds=1)).astimezone(IST).date()
        working_days = {stretch.weekday for stretch in self.hours}
        days = (first_day + timedelta(days=n) for n in range((last_day - first_day).days + 1))
        return all(day.weekday() in working_days for day in days)


class BlockedPeriod:
    """Time a provider is away, such as a holiday. Customers cannot book into it."""

    id: int

    def __init__(self, provider_id: int, slot: TimeSlot, reason: str, now: datetime) -> None:
        if slot.ends_at <= now:
            raise InvalidInputError("Choose a time that has not passed yet.", field="ends_at")
        self.provider_id = provider_id
        self.starts_at = slot.starts_at
        self.ends_at = slot.ends_at
        self.reason = clean_text(reason, "reason", max_length=100, min_length=0)

    @property
    def slot(self) -> TimeSlot:
        return TimeSlot(self.starts_at, self.ends_at)


def ensure_available(
    schedule: WeeklySchedule,
    blocked: Iterable[BlockedPeriod],
    slot: TimeSlot,
    now: datetime,
    *,
    whole_days: bool = False,
) -> None:
    """Refuses a booking the provider cannot take, saying why (PRD 5.4)."""
    if not schedule.has_hours:
        raise _unavailable("This provider has not set their working hours yet.")
    problem = schedule.policy.problem_with(slot, now)
    if problem:
        raise _unavailable(problem)
    fits = schedule.works_every_day_of(slot) if whole_days else schedule.covers(slot)
    if not fits:
        raise _unavailable("The provider does not work at this time. Choose another time.")
    if any(period.slot.overlaps(slot) for period in blocked):
        raise _unavailable("The provider is away at this time. Choose another time.")


def _unavailable(message: str) -> InvalidInputError:
    return InvalidInputError(message, field="starts_at")
