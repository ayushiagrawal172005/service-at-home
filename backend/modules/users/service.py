"""Use cases for people managing their own profile and saved addresses."""

from backend.modules.users.domain import Address, AddressDetails, User
from backend.modules.users.repository import UserRepository


class ProfileService:
    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def update_profile(self, user: User, *, full_name: str, city: str) -> None:
        user.update_profile(full_name=full_name, city=city)
        self._users.save(user)

    def add_address(self, user: User, details: AddressDetails) -> Address:
        address = user.add_address(details)
        self._users.save(user)
        return address

    def remove_address(self, user: User, address_id: int) -> None:
        user.remove_address(address_id)
        self._users.save(user)
