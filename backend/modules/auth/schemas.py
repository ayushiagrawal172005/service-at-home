"""Request and response bodies of the auth endpoints."""

from typing import Literal

from pydantic import BaseModel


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
