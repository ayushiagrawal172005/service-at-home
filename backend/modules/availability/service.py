"""Use cases for providers managing when they work, and customers seeing it."""

from dataclasses import dataclass
from datetime import UTC, datetime

from backend.core.errors import NotFoundError, PermissionDeniedError
from backend.modules.availability.domain import (
    AvailabilityPolicy,
    BlockedPeriod,
    TimeSlot,
    WeeklySchedule,
    WorkingHours,
)
from backend.modules.availability.repository import AvailabilityRepository
from backend.modules.providers.domain import ProviderProfile
from backend.modules.providers.repository import NOT_FOUND, ProviderRepository
from backend.modules.users.domain import User


@dataclass(frozen=True)
class Availability:
    """A provider's week and the time they are away."""

    schedule: WeeklySchedule
    blocked: list[BlockedPeriod]


class AvailabilityService:
    def __init__(self, availability: AvailabilityRepository, providers: ProviderRepository):
        self._availability = availability
        self._providers = providers

    def own(self, user: User) -> Availability:
        return self._of(self._provider_of(user))

    def public(self, provider_id: int) -> Availability:
        provider = self._providers.get(provider_id)
        if not provider.is_bookable:
            raise NotFoundError(NOT_FOUND)
        return self._of(provider)

    def update(
        self, user: User, hours: list[WorkingHours], policy: AvailabilityPolicy
    ) -> Availability:
        provider = self._provider_of(user)
        schedule = self._availability.schedule_of(provider.id)
        schedule.set_hours(hours)
        schedule.set_policy(policy)
        self._availability.save(schedule)
        return self._of(provider)

    def block(self, user: User, slot: TimeSlot, reason: str) -> BlockedPeriod:
        provider = self._provider_of(user)
        block = BlockedPeriod(provider.id, slot, reason, now=datetime.now(UTC))
        self._availability.save(block)
        return block

    def unblock(self, user: User, block_id: int) -> None:
        block = self._availability.block(block_id)
        if block.provider_id != self._provider_of(user).id:
            raise NotFoundError("This blocked period was not found.")
        self._availability.remove(block)

    def _of(self, provider: ProviderProfile) -> Availability:
        return Availability(
            self._availability.schedule_of(provider.id),
            self._availability.upcoming_blocks(provider.id, datetime.now(UTC)),
        )

    def _provider_of(self, user: User) -> ProviderProfile:
        provider = self._providers.find_by_user(user.id)
        if provider is None:
            raise PermissionDeniedError("Set up your provider profile first.")
        return provider
