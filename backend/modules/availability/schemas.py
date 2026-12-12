"""Request and response bodies of the availability endpoints.
Working hours are Indian time ("09:00"); moments carry their time zone."""

from datetime import time
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict

from backend.modules.availability.domain import AvailabilityPolicy, WorkingHours
from backend.modules.availability.service import Availability


class WorkingHoursEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    weekday: int  # 0 is Monday
    starts: time
    ends: time  # at or before `starts` means past midnight


class AvailabilityUpdate(BaseModel):
    hours: list[WorkingHoursEntry]
    min_notice_hours: int = 2
    max_advance_days: int = 90

    def working_hours(self) -> list[WorkingHours]:
        return [WorkingHours(entry.weekday, entry.starts, entry.ends) for entry in self.hours]

    def policy(self) -> AvailabilityPolicy:
        return AvailabilityPolicy(self.min_notice_hours, self.max_advance_days)


class BlockRequest(BaseModel):
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    reason: str = ""


class BlockedPeriodView(BaseModel):
    """What customers see: when, but not why."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    starts_at: AwareDatetime
    ends_at: AwareDatetime


class OwnBlockedPeriodView(BlockedPeriodView):
    reason: str


class AvailabilityView(BaseModel):
    hours: list[WorkingHoursEntry]
    min_notice_hours: int
    max_advance_days: int
    blocked: list[BlockedPeriodView]

    @classmethod
    def of(cls, availability: Availability) -> Self:
        schedule = availability.schedule
        return cls.model_validate(
            {
                "hours": schedule.hours,
                "min_notice_hours": schedule.min_notice_hours,
                "max_advance_days": schedule.max_advance_days,
                "blocked": availability.blocked,
            },
            from_attributes=True,
        )


class OwnAvailabilityView(AvailabilityView):
    blocked: list[OwnBlockedPeriodView]  # type: ignore[assignment]
