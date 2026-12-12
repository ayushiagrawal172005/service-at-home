"""Professionals who offer services, and their verification. Plain Python."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from backend.core.errors import ConflictError, InvalidInputError
from backend.core.text import clean_text
from backend.modules.users.domain import User

MAX_YEARS_EXPERIENCE = 60


class VerificationStatus(StrEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


@dataclass(frozen=True)
class ProviderDetails:
    """What a professional tells customers about themselves."""

    display_name: str
    title: str
    bio: str
    years_experience: int
    city: str

    @classmethod
    def create(
        cls, *, display_name: str, title: str, bio: str, years_experience: int, city: str
    ) -> "ProviderDetails":
        if not 0 <= years_experience <= MAX_YEARS_EXPERIENCE:
            raise InvalidInputError(
                f"Enter between 0 and {MAX_YEARS_EXPERIENCE} years.", field="years_experience"
            )
        return cls(
            display_name=clean_text(display_name, "display_name", max_length=80),
            title=clean_text(title, "title", max_length=80),
            bio=clean_text(bio, "bio", max_length=1000, min_length=20),
            years_experience=years_experience,
            city=clean_text(city, "city", max_length=60),
        )


class ProviderProfile:
    """A user's professional identity. Customers only see it once an admin verifies it."""

    id: int

    def __init__(self, user: User, details: ProviderDetails) -> None:
        self.user = user
        self.status = VerificationStatus.PENDING
        self.verification_note = ""
        self.verified_on: date | None = None
        self.update_details(details)

    @property
    def is_bookable(self) -> bool:
        return self.status == VerificationStatus.VERIFIED and self.user.is_active

    def update_details(self, details: ProviderDetails) -> None:
        """A rejected profile goes back for review once its details change."""
        self.display_name = details.display_name
        self.title = details.title
        self.bio = details.bio
        self.years_experience = details.years_experience
        self.city = details.city
        if self.status == VerificationStatus.REJECTED:
            self.status = VerificationStatus.PENDING
            self.verification_note = ""

    def approve(self, note: str = "") -> None:
        """Approves a new profile, or reinstates a suspended one."""
        self._require_status(
            {VerificationStatus.PENDING, VerificationStatus.SUSPENDED},
            "Only pending or suspended providers can be approved.",
        )
        self._record(VerificationStatus.VERIFIED, clean_text(note, "note", 500, min_length=0))
        self.verified_on = date.today()

    def reject(self, note: str) -> None:
        self._require_status(
            {VerificationStatus.PENDING}, "Only pending providers can be rejected."
        )
        self._record(VerificationStatus.REJECTED, _reason(note))

    def suspend(self, note: str) -> None:
        """Hides a verified provider from customers until an admin approves them again."""
        self._require_status(
            {VerificationStatus.VERIFIED}, "Only verified providers can be suspended."
        )
        self._record(VerificationStatus.SUSPENDED, _reason(note))

    def _require_status(self, allowed: set[VerificationStatus], refusal: str) -> None:
        if self.status not in allowed:
            raise ConflictError(refusal)

    def _record(self, status: VerificationStatus, note: str) -> None:
        self.status = status
        self.verification_note = note


def _reason(note: str) -> str:
    """Rejecting or suspending must tell the provider why."""
    return clean_text(note, "note", 500, min_length=5)
