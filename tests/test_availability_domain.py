from datetime import UTC, datetime, time, timedelta

import pytest

from backend.core.errors import InvalidInputError
from backend.modules.availability.domain import (
    IST,
    AvailabilityPolicy,
    BlockedPeriod,
    TimeSlot,
    WeeklySchedule,
    WorkingHours,
    ensure_available,
)

MONDAY, TUESDAY, SATURDAY, SUNDAY = 0, 1, 5, 6
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=IST)  # a fixed clock: Monday a week earlier


def at(day: int, hour: int, minute: int = 0) -> datetime:
    """A moment in December 2026, Indian time; the 21st is a Monday."""
    return datetime(2026, 12, day, hour, minute, tzinfo=IST)


def slot(starts_at: datetime, hours: float) -> TimeSlot:
    return TimeSlot(starts_at, starts_at + timedelta(hours=hours))


def week(*hours: WorkingHours, notice: int = 2, advance: int = 90) -> WeeklySchedule:
    schedule = WeeklySchedule(provider_id=1)
    schedule.set_hours(hours)
    schedule.set_policy(AvailabilityPolicy(notice, advance))
    return schedule


OFFICE_HOURS = [WorkingHours(day, time(9), time(18)) for day in range(MONDAY, SATURDAY)]


def reason_refused(schedule: WeeklySchedule, booking: TimeSlot, **options: bool) -> str:
    with pytest.raises(InvalidInputError) as problem:
        ensure_available(schedule, [], booking, NOW, **options)
    assert problem.value.field == "starts_at"
    return problem.value.message


def test_a_booking_inside_working_hours_is_available() -> None:
    ensure_available(week(*OFFICE_HOURS), [], slot(at(21, 10), 3), NOW)


@pytest.mark.parametrize(
    "booking",
    [
        slot(at(21, 16), 3),  # runs past 18:00
        slot(at(21, 7), 3),  # starts before 09:00
        slot(at(26, 10), 2),  # Saturday is a day off
    ],
)
def test_a_booking_outside_working_hours_is_refused(booking: TimeSlot) -> None:
    message = reason_refused(week(*OFFICE_HOURS), booking)

    assert message == "The provider does not work at this time. Choose another time."


def test_a_booking_must_fit_one_stretch_of_work() -> None:
    split_day = week(
        WorkingHours(MONDAY, time(9), time(13)), WorkingHours(MONDAY, time(16), time(20))
    )

    ensure_available(split_day, [], slot(at(21, 16), 4), NOW)
    with pytest.raises(InvalidInputError):
        ensure_available(split_day, [], slot(at(21, 12), 2), NOW)  # across the lunch break


def test_a_night_shift_runs_past_midnight() -> None:
    nights = week(WorkingHours(MONDAY, time(20), time(8)))

    ensure_available(nights, [], slot(at(21, 20), 12), NOW)  # Monday 20:00 to Tuesday 08:00
    ensure_available(nights, [], slot(at(22, 2), 4), NOW)  # Tuesday 02:00, still Monday's shift
    with pytest.raises(InvalidInputError):
        ensure_available(nights, [], slot(at(22, 20), 2), NOW)  # Tuesday night is off


def test_times_given_in_utc_are_read_in_indian_time() -> None:
    early_tuesdays = week(WorkingHours(TUESDAY, time(0), time(6)))
    # 19:00 UTC on Monday is 00:30 on Tuesday in India.
    monday_evening_utc = datetime(2026, 12, 21, 19, 0, tzinfo=UTC)

    ensure_available(early_tuesdays, [], slot(monday_evening_utc, 2), NOW)


def test_a_whole_day_booking_needs_every_day_to_be_a_working_day() -> None:
    weekdays = week(*OFFICE_HOURS)

    ensure_available(weekdays, [], slot(at(21, 9), 48), NOW, whole_days=True)  # Mon and Tue
    message = reason_refused(weekdays, slot(at(25, 9), 48), whole_days=True)  # Fri and Sat

    assert message.startswith("The provider does not work")


def test_a_blocked_period_cannot_be_booked() -> None:
    holiday = BlockedPeriod(1, slot(at(21, 0), 24), "Family wedding", now=NOW)

    with pytest.raises(InvalidInputError, match="away"):
        ensure_available(week(*OFFICE_HOURS), [holiday], slot(at(21, 10), 2), NOW)
    ensure_available(week(*OFFICE_HOURS), [holiday], slot(at(22, 10), 2), NOW)


@pytest.mark.parametrize(
    ("booking", "message"),
    [
        (slot(NOW + timedelta(hours=1), 1), "Book at least 2 hours ahead."),
        (slot(NOW + timedelta(days=91), 1), "Bookings open 90 days ahead."),
    ],
)
def test_bookings_respect_the_notice_and_advance_limits(booking: TimeSlot, message: str) -> None:
    all_week = week(*[WorkingHours(day, time(0), time(0)) for day in range(7)])

    assert reason_refused(all_week, booking) == message
    ensure_available(all_week, [], slot(NOW + timedelta(hours=2), 1), NOW)


def test_a_provider_without_working_hours_cannot_be_booked() -> None:
    message = reason_refused(week(), slot(at(21, 10), 2))

    assert message == "This provider has not set their working hours yet."


def test_back_to_back_slots_do_not_overlap() -> None:
    morning = slot(at(21, 9), 3)

    assert not morning.overlaps(slot(at(21, 12), 2))
    assert morning.overlaps(slot(at(21, 11), 2))
    assert morning.contains(slot(at(21, 10), 1))


@pytest.mark.parametrize(
    ("make", "field"),
    [
        (lambda: TimeSlot(at(21, 12), at(21, 10)), "ends_at"),
        (lambda: TimeSlot(datetime(2026, 12, 21, 9), datetime(2026, 12, 21, 10)), "starts_at"),
        (lambda: AvailabilityPolicy(min_notice_hours=200), "min_notice_hours"),
        (lambda: AvailabilityPolicy(max_advance_days=0), "max_advance_days"),
        (lambda: WorkingHours(7, time(9), time(17)), "hours"),
        (lambda: BlockedPeriod(1, slot(at(1, 9), 2), "", now=NOW), "ends_at"),  # already past
    ],
)
def test_values_that_make_no_sense_are_refused(make: object, field: str) -> None:
    with pytest.raises(InvalidInputError) as problem:
        make()  # type: ignore[operator]

    assert problem.value.field == field
