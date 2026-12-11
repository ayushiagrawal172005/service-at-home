"""Request and response bodies for accounts, profiles and addresses."""

from pydantic import BaseModel

from backend.modules.users.domain import Address, Role, User


class UserView(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    city: str
    roles: list[Role]

    @classmethod
    def of(cls, user: User) -> "UserView":
        return cls(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            phone=user.phone,
            city=user.city,
            roles=user.roles,
        )


class ProfileUpdate(BaseModel):
    full_name: str
    city: str


class AddressRequest(BaseModel):
    label: str
    line1: str
    line2: str = ""
    city: str
    state: str
    pincode: str


class AddressView(BaseModel):
    id: int
    label: str
    line1: str
    line2: str
    city: str
    state: str
    pincode: str

    @classmethod
    def of(cls, address: Address) -> "AddressView":
        return cls(
            id=address.id,
            label=address.label,
            line1=address.line1,
            line2=address.line2,
            city=address.city,
            state=address.state,
            pincode=address.pincode,
        )
