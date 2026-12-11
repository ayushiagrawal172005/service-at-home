"""Request and response bodies of the provider endpoints. Each view adds to the one before,
so private fields can never leak into the public one by accident."""

from datetime import date

from pydantic import BaseModel, ConfigDict

from backend.modules.providers.domain import VerificationStatus
from backend.modules.providers.verification_service import Decision


class ProviderDetailsRequest(BaseModel):
    display_name: str
    title: str
    bio: str
    years_experience: int
    city: str


class PublicProviderView(BaseModel):
    """What customers see. Never the verification note, email or mobile number."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str
    title: str
    bio: str
    years_experience: int
    city: str
    verified_on: date | None


class OwnProviderView(PublicProviderView):
    """What the provider sees: also where their verification stands."""

    status: VerificationStatus
    verification_note: str


class ProviderContact(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str
    email: str
    phone: str


class AdminProviderView(OwnProviderView):
    """What admins see: also how to contact the provider to check their documents."""

    user: ProviderContact


class VerificationRequest(BaseModel):
    decision: Decision
    note: str = ""
