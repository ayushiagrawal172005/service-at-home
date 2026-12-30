from datetime import timedelta

import pytest

from backend.core.config import Settings
from backend.core.errors import AuthenticationError, TooManyAttemptsError
from backend.core.security import PasswordHasher, SessionClaims, TokenService
from backend.modules.auth.rate_limiter import LoginRateLimiter

SECRET = "test-secret-key-that-is-long-enough-for-hs256"
CLAIMS = SessionClaims(user_id=7, session_version=3)


def test_production_refuses_the_development_secret_key() -> None:
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(database_url="sqlite://", is_production=True)


def test_token_carries_the_session_claims() -> None:
    tokens = TokenService(SECRET)

    assert tokens.read(tokens.issue(CLAIMS)) == CLAIMS


def test_expired_token_is_rejected() -> None:
    tokens = TokenService(SECRET, lifetime=timedelta(seconds=-1))

    with pytest.raises(AuthenticationError):
        tokens.read(tokens.issue(CLAIMS))


def test_token_signed_with_another_key_is_rejected() -> None:
    forged = TokenService("another-secret-key-that-is-long-enough-xx").issue(CLAIMS)

    with pytest.raises(AuthenticationError):
        TokenService(SECRET).read(forged)


def test_password_check_accepts_only_the_original_password() -> None:
    hasher = PasswordHasher(rounds=4)
    password_hash = hasher.hash("StrongPass1")

    assert hasher.verify("StrongPass1", password_hash)
    assert not hasher.verify("StrongPass2", password_hash)
    assert not hasher.verify("x" * 100, password_hash)


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_login_is_blocked_after_too_many_failures_until_the_window_passes() -> None:
    clock = FakeClock()
    limiter = LoginRateLimiter(max_failures=2, window_seconds=60, clock=clock)
    limiter.record_failure("ayesha@example.com")
    limiter.record_failure("ayesha@example.com")

    with pytest.raises(TooManyAttemptsError):
        limiter.ensure_allowed("ayesha@example.com")
    limiter.ensure_allowed("someone-else@example.com")

    clock.now = 61
    limiter.ensure_allowed("ayesha@example.com")
