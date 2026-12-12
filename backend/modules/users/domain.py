"""Accounts and the values that describe them. Plain Python: no web or database code."""

import re
from dataclasses import dataclass
from enum import StrEnum

from backend.core.errors import ConflictError, InvalidInputError, NotFoundError
from backend.core.text import clean_text

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
MOBILE_PATTERN = re.compile(r"[6-9]\d{9}")
PIN_CODE_PATTERN = re.compile(r"[1-9]\d{5}")


class Email:
    """A valid email address, stored in lowercase."""

    MAX_LENGTH = 254

    def __init__(self, raw: str) -> None:
        value = raw.strip().lower()
        if len(value) > self.MAX_LENGTH or not EMAIL_PATTERN.fullmatch(value):
            raise InvalidInputError("Enter a valid email address.", field="email")
        self.value = value


class PhoneNumber:
    """An Indian mobile number, stored as 10 digits without the +91 country code."""

    def __init__(self, raw: str) -> None:
        value = re.sub(r"[\s-]", "", raw).removeprefix("+91")
        if not MOBILE_PATTERN.fullmatch(value):
            raise InvalidInputError(
                "Enter a valid 10-digit mobile number starting with 6, 7, 8 or 9.", field="phone"
            )
        self.value = value


class NewPassword:
    """A password strong enough to accept; only its hash is ever stored."""

    MIN_LENGTH = 8
    MAX_BYTES = 72  # bcrypt ignores anything longer

    def __init__(self, raw: str, field: str = "password") -> None:
        if not self._is_strong(raw):
            raise InvalidInputError(
                f"Use at least {self.MIN_LENGTH} characters, including a letter and a number.",
                field=field,
            )
        if len(raw.encode()) > self.MAX_BYTES:
            raise InvalidInputError("This password is too long.", field=field)
        self.value = raw

    def _is_strong(self, raw: str) -> bool:
        has_letter = any(character.isalpha() for character in raw)
        has_digit = any(character.isdigit() for character in raw)
        return len(raw) >= self.MIN_LENGTH and has_letter and has_digit


type LoginId = Email | PhoneNumber


def parse_login_id(raw: str) -> LoginId:
    """People log in with either their email address or their mobile number."""
    try:
        return Email(raw) if "@" in raw else PhoneNumber(raw)
    except InvalidInputError as error:
        raise InvalidInputError(
            "Enter your email address or 10-digit mobile number.", field="identifier"
        ) from error


class PinCode:
    """An Indian postal PIN code: 6 digits, never starting with 0."""

    def __init__(self, raw: str) -> None:
        value = raw.replace(" ", "")
        if not PIN_CODE_PATTERN.fullmatch(value):
            raise InvalidInputError("Enter a valid 6-digit PIN code.", field="pincode")
        self.value = value


@dataclass(frozen=True)
class AddressDetails:
    """A place where a service can be delivered."""

    label: str
    line1: str
    line2: str
    city: str
    state: str
    pincode: PinCode

    @classmethod
    def create(
        cls, *, label: str, line1: str, line2: str, city: str, state: str, pincode: str
    ) -> "AddressDetails":
        return cls(
            label=clean_text(label, "label", max_length=30),
            line1=clean_text(line1, "line1", max_length=100),
            line2=clean_text(line2, "line2", max_length=100, min_length=0),
            city=clean_text(city, "city", max_length=60),
            state=clean_text(state, "state", max_length=50),
            pincode=PinCode(pincode),
        )


class Address:
    """A saved address, owned by one user."""

    id: int

    def __init__(self, details: AddressDetails) -> None:
        self.label = details.label
        self.line1 = details.line1
        self.line2 = details.line2
        self.city = details.city
        self.state = details.state
        self.pincode = details.pincode.value

    def one_line(self) -> str:
        """How a booking keeps the address, such as "Flat 4, MG Road, Jaipur, Rajasthan 302001"."""
        lines = ", ".join(part for part in (self.line1, self.line2, self.city) if part)
        return f"{lines}, {self.state} {self.pincode}"


@dataclass(frozen=True)
class AccountDetails:
    """What a person tells us about themselves when they open an account."""

    full_name: str
    email: Email
    phone: PhoneNumber
    city: str

    @classmethod
    def create(cls, *, full_name: str, email: str, phone: str, city: str) -> "AccountDetails":
        return cls(
            full_name=clean_text(full_name, "full_name", max_length=100),
            email=Email(email),
            phone=PhoneNumber(phone),
            city=clean_text(city, "city", max_length=60),
        )


class Role(StrEnum):
    CUSTOMER = "customer"
    ADMIN = "admin"


class User:
    """An account. Every account can book services; admins also run the platform."""

    MAX_ADDRESSES = 10

    id: int

    def __init__(self, details: AccountDetails, password_hash: str) -> None:
        self.full_name = details.full_name
        self.email = details.email.value
        self.phone = details.phone.value
        self.city = details.city
        self.password_hash = password_hash
        self.is_admin = False
        self.is_active = True
        self.session_version = 1
        self.addresses: list[Address] = []

    @property
    def roles(self) -> list[Role]:
        return [Role.CUSTOMER, Role.ADMIN] if self.is_admin else [Role.CUSTOMER]

    def update_profile(self, *, full_name: str, city: str) -> None:
        """Email and mobile cannot change yet: that needs OTP re-verification."""
        self.full_name = clean_text(full_name, "full_name", max_length=100)
        self.city = clean_text(city, "city", max_length=60)

    def add_address(self, details: AddressDetails) -> Address:
        if len(self.addresses) >= self.MAX_ADDRESSES:
            raise InvalidInputError(
                f"You can save up to {self.MAX_ADDRESSES} addresses. Remove one to add another."
            )
        address = Address(details)
        self.addresses.append(address)
        return address

    def remove_address(self, address_id: int) -> None:
        self.addresses.remove(self.address(address_id))

    def address(self, address_id: int) -> Address:
        # Someone else's address is "not found", so its existence is not revealed.
        for address in self.addresses:
            if address.id == address_id:
                return address
        raise NotFoundError("This address was not found.")

    def grant_admin(self) -> None:
        self.is_admin = True

    def suspend(self) -> None:
        """Logs the person out everywhere and keeps them out until an admin activates them."""
        if not self.is_active:
            raise ConflictError("This account is already suspended.")
        self.is_active = False
        self.end_all_sessions()

    def activate(self) -> None:
        if self.is_active:
            raise ConflictError("This account is already active.")
        self.is_active = True

    def change_password(self, new_password_hash: str) -> None:
        self.password_hash = new_password_hash
        self.end_all_sessions()

    def end_all_sessions(self) -> None:
        """Every session token carries the version it was issued with; older ones stop working."""
        self.session_version += 1

    def is_session_current(self, session_version: int) -> bool:
        return session_version == self.session_version
