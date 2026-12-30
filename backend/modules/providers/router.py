"""Provider endpoints: professionals manage their profile; admins verify it; anyone views it."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from backend.core.database import DbSession
from backend.modules.admin.audit_log import AuditLog
from backend.modules.auth.dependencies import CurrentAdmin, CurrentUser
from backend.modules.providers.domain import ProviderDetails, VerificationStatus
from backend.modules.providers.repository import ProviderRepository
from backend.modules.providers.schemas import (
    AdminProviderView,
    OwnProviderView,
    ProviderDetailsRequest,
    PublicProviderView,
    VerificationRequest,
)
from backend.modules.providers.service import ProviderService
from backend.modules.providers.verification_service import VerificationService

router = APIRouter(tags=["providers"])


def get_provider_service(session: DbSession) -> ProviderService:
    return ProviderService(ProviderRepository(session))


def get_verification_service(session: DbSession) -> VerificationService:
    return VerificationService(ProviderRepository(session), AuditLog(session))


ProviderServiceDep = Annotated[ProviderService, Depends(get_provider_service)]
VerificationServiceDep = Annotated[VerificationService, Depends(get_verification_service)]


def details_of(body: ProviderDetailsRequest) -> ProviderDetails:
    return ProviderDetails.create(**body.model_dump())


@router.post("/api/providers/profile", status_code=status.HTTP_201_CREATED)
def become_provider(
    body: ProviderDetailsRequest, user: CurrentUser, providers: ProviderServiceDep
) -> OwnProviderView:
    """Create your provider profile; it waits for an admin to verify it."""
    return OwnProviderView.model_validate(providers.create(user, details_of(body)))


@router.put("/api/providers/profile")
def update_provider_profile(
    body: ProviderDetailsRequest, user: CurrentUser, providers: ProviderServiceDep
) -> OwnProviderView:
    return OwnProviderView.model_validate(providers.update(user, details_of(body)))


@router.get("/api/providers/me")
def read_own_provider_profile(user: CurrentUser, providers: ProviderServiceDep) -> OwnProviderView:
    """Your provider profile, with its verification status and the admin's note."""
    return OwnProviderView.model_validate(providers.own(user))


@router.get("/api/providers/{provider_id}")
def read_provider(provider_id: int, providers: ProviderServiceDep) -> PublicProviderView:
    """A verified provider's public profile."""
    return PublicProviderView.model_validate(providers.public(provider_id))


@router.get("/api/admin/providers")
def list_providers(
    admin: CurrentAdmin,
    verification: VerificationServiceDep,
    status: VerificationStatus | None = None,
) -> list[AdminProviderView]:
    """Providers with the given status, oldest first; every provider when no status is given."""
    return [
        AdminProviderView.model_validate(provider) for provider in verification.providers(status)
    ]


@router.put("/api/admin/providers/{provider_id}/verify")
def verify_provider(
    provider_id: int,
    body: VerificationRequest,
    admin: CurrentAdmin,
    verification: VerificationServiceDep,
) -> AdminProviderView:
    """Approve, reject or suspend a provider. Rejecting or suspending needs a note."""
    provider = verification.decide(admin, provider_id, body.decision, body.note)
    return AdminProviderView.model_validate(provider)
