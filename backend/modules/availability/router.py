"""Availability endpoints: providers set when they work; anyone sees a verified provider's week.

Registered before the providers router, so /api/providers/availability is not read as a
provider ID."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from backend.core.database import DbSession
from backend.modules.auth.dependencies import CurrentUser
from backend.modules.availability.domain import TimeSlot
from backend.modules.availability.repository import AvailabilityRepository
from backend.modules.availability.schemas import (
    AvailabilityUpdate,
    AvailabilityView,
    BlockRequest,
    OwnAvailabilityView,
    OwnBlockedPeriodView,
)
from backend.modules.availability.service import AvailabilityService
from backend.modules.providers.repository import ProviderRepository

router = APIRouter(tags=["availability"])


def get_availability_service(session: DbSession) -> AvailabilityService:
    return AvailabilityService(AvailabilityRepository(session), ProviderRepository(session))


AvailabilityServiceDep = Annotated[AvailabilityService, Depends(get_availability_service)]


@router.get("/api/providers/availability")
def read_own_availability(
    user: CurrentUser, availability: AvailabilityServiceDep
) -> OwnAvailabilityView:
    """Your working hours, booking policy and upcoming blocked periods."""
    return OwnAvailabilityView.of(availability.own(user))


@router.put("/api/providers/availability")
def update_availability(
    body: AvailabilityUpdate, user: CurrentUser, availability: AvailabilityServiceDep
) -> OwnAvailabilityView:
    """Replace your whole week of working hours and your booking policy.
    Hours are Indian time; a stretch ending at or before its start runs past midnight."""
    updated = availability.update(user, body.working_hours(), body.policy())
    return OwnAvailabilityView.of(updated)


@router.post("/api/providers/availability/blocks", status_code=status.HTTP_201_CREATED)
def block_time(
    body: BlockRequest, user: CurrentUser, availability: AvailabilityServiceDep
) -> OwnBlockedPeriodView:
    """Mark time you are away, such as a holiday. Customers cannot book into it."""
    block = availability.block(user, TimeSlot(body.starts_at, body.ends_at), body.reason)
    return OwnBlockedPeriodView.model_validate(block)


@router.delete(
    "/api/providers/availability/blocks/{block_id}", status_code=status.HTTP_204_NO_CONTENT
)
def unblock_time(
    block_id: int, user: CurrentUser, availability: AvailabilityServiceDep
) -> Response:
    availability.unblock(user, block_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/api/providers/{provider_id}/availability")
def read_availability(provider_id: int, availability: AvailabilityServiceDep) -> AvailabilityView:
    """A verified provider's working hours and the upcoming times they are away."""
    return AvailabilityView.of(availability.public(provider_id))
