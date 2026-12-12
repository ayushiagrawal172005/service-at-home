"""Admin console endpoints not owned by another module: the dashboard, accounts, every
booking and the audit log. All of them are for administrators only."""

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.core.database import DbSession
from backend.modules.admin.audit_log import AuditLog
from backend.modules.admin.dashboard_service import DashboardService
from backend.modules.admin.schemas import (
    AccountChange,
    AdminUserView,
    AuditEntryView,
    DashboardView,
)
from backend.modules.admin.user_admin_service import RoleFilter, UserAdminService
from backend.modules.auth.dependencies import CurrentAdmin
from backend.modules.bookings.domain import BookingStatus
from backend.modules.bookings.router import BookingServiceDep
from backend.modules.bookings.schemas import BookingView
from backend.modules.listings.repository import ListingRepository
from backend.modules.providers.repository import ProviderRepository
from backend.modules.users.repository import UserRepository

router = APIRouter(prefix="/api/admin", tags=["admin"])


def get_user_admin_service(session: DbSession) -> UserAdminService:
    return UserAdminService(
        session, UserRepository(session), ProviderRepository(session), AuditLog(session)
    )


UserAdminServiceDep = Annotated[UserAdminService, Depends(get_user_admin_service)]


@router.get("/dashboard")
def read_dashboard(admin: CurrentAdmin, session: DbSession) -> DashboardView:
    """Platform figures. Money is from completed bookings."""
    figures = DashboardService(session, ListingRepository(session)).figures()
    return DashboardView.model_validate(figures)


@router.get("/users")
def search_users(
    admin: CurrentAdmin, accounts: UserAdminServiceDep, q: str = "", role: RoleFilter | None = None
) -> list[AdminUserView]:
    """Up to 50 accounts, newest first, matching a name, email or mobile number."""
    return [AdminUserView.of(account) for account in accounts.search(q, role)]


@router.put("/users/{user_id}/suspend")
def suspend_user(
    user_id: int,
    admin: CurrentAdmin,
    accounts: UserAdminServiceDep,
    body: AccountChange | None = None,
) -> AdminUserView:
    """Log someone out everywhere and keep them out; their services are hidden."""
    reason = body.reason if body else ""
    return AdminUserView.of(accounts.suspend(admin, user_id, reason))


@router.put("/users/{user_id}/activate")
def activate_user(
    user_id: int,
    admin: CurrentAdmin,
    accounts: UserAdminServiceDep,
    body: AccountChange | None = None,
) -> AdminUserView:
    reason = body.reason if body else ""
    return AdminUserView.of(accounts.activate(admin, user_id, reason))


@router.get("/bookings")
def list_all_bookings(
    admin: CurrentAdmin, bookings: BookingServiceDep, status: BookingStatus | None = None
) -> list[BookingView]:
    """Every booking on the platform, latest start first."""
    return [BookingView.of(booking, admin) for booking in bookings.everyone(status)]


@router.get("/audit-log")
def read_audit_log(admin: CurrentAdmin, session: DbSession) -> list[AuditEntryView]:
    """The latest 100 admin actions, newest first."""
    return [AuditEntryView.of(entry) for entry in AuditLog(session).recent()]
