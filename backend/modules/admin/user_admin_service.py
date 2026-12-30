"""Use cases for admins finding accounts and suspending or activating them."""

from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.core.errors import InvalidInputError, NotFoundError
from backend.core.text import escape_like
from backend.modules.admin.audit_log import AuditLog, with_note
from backend.modules.admin.domain import AuditAction
from backend.modules.providers.domain import ProviderProfile
from backend.modules.providers.mapping import provider_profiles_table
from backend.modules.providers.repository import ProviderRepository
from backend.modules.users.domain import User
from backend.modules.users.mapping import users_table
from backend.modules.users.repository import UserRepository


class RoleFilter(StrEnum):
    """Every account is a customer, so only these narrow a search."""

    PROVIDER = "provider"
    ADMIN = "admin"


@dataclass(frozen=True)
class Account:
    user: User
    provider: ProviderProfile | None


class UserAdminService:
    MAX_RESULTS = 50

    def __init__(
        self,
        session: Session,
        users: UserRepository,
        providers: ProviderRepository,
        audit: AuditLog,
    ) -> None:
        self._session = session
        self._users = users
        self._providers = providers
        self._audit = audit

    def search(self, keyword: str, role: RoleFilter | None) -> list[Account]:
        """Newest accounts first, matching the name, email or mobile number."""
        account = users_table.c
        query = select(User, ProviderProfile).outerjoin(
            provider_profiles_table, provider_profiles_table.c.user_id == account.id
        )
        if keyword := keyword.strip():
            pattern = f"%{escape_like(keyword)}%"
            query = query.where(
                or_(
                    account.full_name.ilike(pattern, escape="\\"),
                    account.email.ilike(pattern, escape="\\"),
                    account.phone.ilike(pattern, escape="\\"),
                )
            )
        if role is RoleFilter.ADMIN:
            query = query.where(account.is_admin)
        if role is RoleFilter.PROVIDER:
            query = query.where(provider_profiles_table.c.id.is_not(None))
        query = query.order_by(account.id.desc()).limit(self.MAX_RESULTS)
        return [Account(user, provider) for user, provider in self._session.execute(query)]

    def suspend(self, admin: User, user_id: int, reason: str) -> Account:
        """Logs the person out everywhere and hides their services until activated."""
        if user_id == admin.id:
            raise InvalidInputError("You cannot suspend your own account.")
        user = self._user(user_id)
        user.suspend()
        return self._recorded(admin, AuditAction.SUSPEND_USER, user, reason)

    def activate(self, admin: User, user_id: int, reason: str) -> Account:
        user = self._user(user_id)
        user.activate()
        return self._recorded(admin, AuditAction.ACTIVATE_USER, user, reason)

    def _user(self, user_id: int) -> User:
        user = self._users.find_by_id(user_id)
        if user is None:
            raise NotFoundError("This account was not found.")
        return user

    def _recorded(self, admin: User, action: AuditAction, user: User, reason: str) -> Account:
        self._users.save(user)
        self._audit.record(
            admin, action, user.id, with_note(f"{user.full_name} ({user.email})", reason)
        )
        return Account(user, self._providers.find_by_user(user.id))
