"""Endpoints for managing your own profile and saved addresses."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from backend.core.database import DbSession
from backend.modules.auth.dependencies import CurrentUser
from backend.modules.users.domain import AddressDetails
from backend.modules.users.repository import UserRepository
from backend.modules.users.schemas import AddressRequest, AddressView, ProfileUpdate, UserView
from backend.modules.users.service import ProfileService

router = APIRouter(prefix="/api/users", tags=["profile"])


def get_profile_service(session: DbSession) -> ProfileService:
    return ProfileService(UserRepository(session))


ProfileServiceDep = Annotated[ProfileService, Depends(get_profile_service)]


@router.put("/profile")
def update_profile(body: ProfileUpdate, user: CurrentUser, profiles: ProfileServiceDep) -> UserView:
    """Change your name and city."""
    profiles.update_profile(user, full_name=body.full_name, city=body.city)
    return UserView.of(user)


@router.get("/addresses")
def list_addresses(user: CurrentUser) -> list[AddressView]:
    return [AddressView.of(address) for address in user.addresses]


@router.post("/addresses", status_code=status.HTTP_201_CREATED)
def add_address(
    body: AddressRequest, user: CurrentUser, profiles: ProfileServiceDep
) -> AddressView:
    """Save an address to pick when booking (up to 10)."""
    details = AddressDetails.create(
        label=body.label,
        line1=body.line1,
        line2=body.line2,
        city=body.city,
        state=body.state,
        pincode=body.pincode,
    )
    return AddressView.of(profiles.add_address(user, details))


@router.delete("/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_address(address_id: int, user: CurrentUser, profiles: ProfileServiceDep) -> None:
    profiles.remove_address(user, address_id)
