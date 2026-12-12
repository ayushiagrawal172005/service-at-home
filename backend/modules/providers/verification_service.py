"""Use cases for admins reviewing providers. Separate from ProviderService: a different actor."""

from enum import StrEnum

from backend.modules.admin.audit_log import AuditLog, with_note
from backend.modules.admin.domain import AuditAction
from backend.modules.providers.domain import ProviderProfile, VerificationStatus
from backend.modules.providers.repository import ProviderRepository
from backend.modules.users.domain import User


class Decision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    SUSPEND = "suspend"


AUDIT_ACTIONS = {
    Decision.APPROVE: AuditAction.APPROVE_PROVIDER,
    Decision.REJECT: AuditAction.REJECT_PROVIDER,
    Decision.SUSPEND: AuditAction.SUSPEND_PROVIDER,
}


class VerificationService:
    def __init__(self, providers: ProviderRepository, audit: AuditLog) -> None:
        self._providers = providers
        self._audit = audit

    def providers(self, status: VerificationStatus | None) -> list[ProviderProfile]:
        return self._providers.with_status(status)

    def decide(
        self, admin: User, provider_id: int, decision: Decision, note: str
    ) -> ProviderProfile:
        provider = self._providers.get(provider_id)
        match decision:
            case Decision.APPROVE:
                provider.approve(note)
            case Decision.REJECT:
                provider.reject(note)
            case Decision.SUSPEND:
                provider.suspend(note)
        self._providers.save(provider)
        details = with_note(provider.display_name, note)
        self._audit.record(admin, AUDIT_ACTIONS[decision], provider.id, details)
        return provider
