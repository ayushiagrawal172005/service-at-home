"""Request and response bodies of the admin console endpoints. Amounts are whole paise."""

from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict

from backend.modules.admin.domain import AuditAction, AuditEntry
from backend.modules.admin.user_admin_service import Account
from backend.modules.bookings.domain import BookingStatus
from backend.modules.providers.domain import VerificationStatus


class DashboardView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    users: int
    providers: int
    verified_providers: int
    pending_verifications: int
    live_listings: int
    bookings_by_status: dict[BookingStatus, int]
    completed_value_paise: int
    commission_paise: int


class AdminUserView(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    city: str
    is_admin: bool
    is_active: bool
    provider_id: int | None
    provider_status: VerificationStatus | None

    @classmethod
    def of(cls, account: Account) -> Self:
        user, provider = account.user, account.provider
        return cls(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            phone=user.phone,
            city=user.city,
            is_admin=user.is_admin,
            is_active=user.is_active,
            provider_id=provider.id if provider else None,
            provider_status=provider.status if provider else None,
        )


class AccountChange(BaseModel):
    reason: str = ""


class AuditEntryView(BaseModel):
    id: int
    admin_name: str
    action: AuditAction
    target_type: str
    target_id: int
    details: str
    at: AwareDatetime

    @classmethod
    def of(cls, entry: AuditEntry) -> Self:
        return cls(
            id=entry.id,
            admin_name=entry.admin.full_name,
            action=entry.action,
            target_type=entry.target_type,
            target_id=entry.target_id,
            details=entry.details,
            at=entry.at,
        )
