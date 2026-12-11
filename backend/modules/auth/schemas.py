"""Request and response bodies of the auth endpoints."""

from typing import Literal

from pydantic import BaseModel

from backend.modules.users.domain import Role, User


class SignUpRequest(BaseModel):
    full_name: str
    email: str
    phone: str
    city: str
    password: str


class LoginRequest(BaseModel):
    identifier: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class AccessToken(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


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
