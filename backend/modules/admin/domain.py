"""The record of what administrators did (PRD 13). Plain Python."""

from datetime import datetime
from enum import StrEnum

from backend.modules.users.domain import User


class AuditAction(StrEnum):
    """Each value starts with the kind of thing it acts on."""

    APPROVE_PROVIDER = "provider.approve"
    REJECT_PROVIDER = "provider.reject"
    SUSPEND_PROVIDER = "provider.suspend"
    CREATE_CATEGORY = "category.create"
    UPDATE_CATEGORY = "category.update"
    SUSPEND_USER = "user.suspend"
    ACTIVATE_USER = "user.activate"
    CANCEL_BOOKING = "booking.cancel"

    @property
    def target_type(self) -> str:
        return self.value.split(".")[0]


class AuditEntry:
    """One admin action. Never changed once written."""

    id: int

    def __init__(
        self, admin: User, action: AuditAction, target_id: int, details: str, at: datetime
    ) -> None:
        self.admin = admin
        self.action = action
        self.target_type = action.target_type
        self.target_id = target_id
        self.details = details
        self.at = at
