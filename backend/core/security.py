"""Our own small wrappers around the password-hashing and token libraries."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from backend.core.errors import AuthenticationError

SESSION_LIFETIME = timedelta(days=7)
SESSION_ENDED = "Your session has ended. Please log in again."


class PasswordHasher:
    """Hashes passwords with bcrypt; plain passwords are never stored."""

    def __init__(self, rounds: int = 12) -> None:
        self._rounds = rounds
        # Checked against when an account does not exist, so the response takes as long
        # as for a real account and does not reveal which accounts exist.
        self.decoy_hash = self.hash("decoy password for unknown accounts")

    def hash(self, password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt(self._rounds)).decode()

    def verify(self, password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode(), password_hash.encode())
        except ValueError:  # longer than bcrypt's 72-byte limit, so it cannot match
            return False


@dataclass(frozen=True)
class SessionClaims:
    user_id: int
    session_version: int


class TokenService:
    """Issues and reads signed session tokens (JWT)."""

    _ALGORITHM = "HS256"

    def __init__(self, secret_key: str, lifetime: timedelta = SESSION_LIFETIME) -> None:
        self._secret_key = secret_key
        self._lifetime = lifetime

    def issue(self, claims: SessionClaims) -> str:
        now = datetime.now(UTC)
        payload = {
            "sub": str(claims.user_id),
            "ver": claims.session_version,
            "iat": now,
            "exp": now + self._lifetime,
        }
        return jwt.encode(payload, self._secret_key, algorithm=self._ALGORITHM)

    def read(self, token: str) -> SessionClaims:
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._ALGORITHM],
                options={"require": ["sub", "ver", "exp"]},
            )
            return SessionClaims(user_id=int(payload["sub"]), session_version=int(payload["ver"]))
        except (jwt.InvalidTokenError, ValueError) as error:
            raise AuthenticationError(SESSION_ENDED) from error
