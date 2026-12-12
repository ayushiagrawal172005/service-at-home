"""Use cases for opening accounts and managing sessions."""

from dataclasses import dataclass

from backend.core.errors import AuthenticationError, ConflictError, InvalidInputError
from backend.core.security import SESSION_ENDED, PasswordHasher, SessionClaims, TokenService
from backend.modules.auth.rate_limiter import LoginRateLimiter
from backend.modules.users.domain import AccountDetails, LoginId, NewPassword, User
from backend.modules.users.repository import UserRepository

WRONG_CREDENTIALS = "The email, mobile number or password is incorrect."
SUSPENDED = "This account is suspended. Please contact support."


@dataclass(frozen=True)
class AuthenticatedSession:
    user: User
    token: str


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        *,
        hasher: PasswordHasher,
        tokens: TokenService,
        login_limiter: LoginRateLimiter,
    ) -> None:
        self._users = users
        self._hasher = hasher
        self._tokens = tokens
        self._login_limiter = login_limiter

    def register(self, details: AccountDetails, password: NewPassword) -> AuthenticatedSession:
        user = self._open_account(details, password)
        return self._start_session(user)

    def create_admin(self, details: AccountDetails, password: NewPassword) -> User:
        user = self._open_account(details, password)
        user.grant_admin()
        return user

    def login(self, login_id: LoginId, password: str) -> AuthenticatedSession:
        self._login_limiter.ensure_allowed(login_id.value)
        user = self._users.find_by_login(login_id)
        stored_hash = user.password_hash if user else self._hasher.decoy_hash
        if not self._hasher.verify(password, stored_hash) or user is None:
            self._login_limiter.record_failure(login_id.value)
            raise AuthenticationError(WRONG_CREDENTIALS)
        self._login_limiter.clear(login_id.value)
        if not user.is_active:  # told only after the right password, so it reveals nothing
            raise AuthenticationError(SUSPENDED)
        return self._start_session(user)

    def authenticate(self, token: str) -> User:
        claims = self._tokens.read(token)
        user = self._users.find_by_id(claims.user_id)
        if (
            user is None
            or not user.is_active
            or not user.is_session_current(claims.session_version)
        ):
            raise AuthenticationError(SESSION_ENDED)
        return user

    def logout(self, user: User) -> None:
        user.end_all_sessions()

    def change_password(
        self, user: User, current_password: str, new_password: NewPassword
    ) -> AuthenticatedSession:
        """Ends every other session and starts a fresh one for the caller."""
        if not self._hasher.verify(current_password, user.password_hash):
            raise InvalidInputError("Your current password is incorrect.", field="current_password")
        user.change_password(self._hasher.hash(new_password.value))
        return self._start_session(user)

    def _open_account(self, details: AccountDetails, password: NewPassword) -> User:
        self._ensure_not_registered(details)
        user = User(details, self._hasher.hash(password.value))
        self._users.save(user)
        return user

    def _ensure_not_registered(self, details: AccountDetails) -> None:
        if self._users.find_by_login(details.email):
            raise ConflictError("An account with this email address already exists.", field="email")
        if self._users.find_by_login(details.phone):
            raise ConflictError("An account with this mobile number already exists.", field="phone")

    def _start_session(self, user: User) -> AuthenticatedSession:
        claims = SessionClaims(user_id=user.id, session_version=user.session_version)
        return AuthenticatedSession(user=user, token=self._tokens.issue(claims))
