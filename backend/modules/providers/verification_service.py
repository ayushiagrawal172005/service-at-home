"""Use cases for admins reviewing providers. Separate from ProviderService: a different actor."""

from enum import StrEnum

from backend.modules.providers.domain import ProviderProfile, VerificationStatus
from backend.modules.providers.repository import ProviderRepository


class Decision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    SUSPEND = "suspend"


class VerificationService:
    def __init__(self, providers: ProviderRepository) -> None:
        self._providers = providers

    def providers(self, status: VerificationStatus | None) -> list[ProviderProfile]:
        return self._providers.with_status(status)

    def decide(self, provider_id: int, decision: Decision, note: str) -> ProviderProfile:
        provider = self._providers.get(provider_id)
        match decision:
            case Decision.APPROVE:
                provider.approve(note)
            case Decision.REJECT:
                provider.reject(note)
            case Decision.SUSPEND:
                provider.suspend(note)
        self._providers.save(provider)
        return provider
