"""Slows down password guessing (PRD 17)."""

import time
from collections.abc import Callable
from threading import Lock

from backend.core.errors import TooManyAttemptsError


class LoginRateLimiter:
    """Blocks logins to an account for a while after too many wrong passwords.

    Kept in memory, so it is per server process; a shared store replaces it when the
    API runs on more than one server.
    """

    def __init__(
        self,
        max_failures: int = 5,
        window_seconds: float = 15 * 60,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_failures = max_failures
        self._window_seconds = window_seconds
        self._clock = clock
        self._failures: dict[str, list[float]] = {}
        self._lock = Lock()

    def ensure_allowed(self, account_key: str) -> None:
        with self._lock:
            failures = self._recent_failures(account_key)
        if failures >= self._max_failures:
            minutes = round(self._window_seconds / 60)
            raise TooManyAttemptsError(
                f"Too many failed attempts. Please wait {minutes} minutes and try again."
            )

    def record_failure(self, account_key: str) -> None:
        with self._lock:
            self._failures.setdefault(account_key, []).append(self._clock())

    def clear(self, account_key: str) -> None:
        with self._lock:
            self._failures.pop(account_key, None)

    def _recent_failures(self, account_key: str) -> int:
        cutoff = self._clock() - self._window_seconds
        recent = [moment for moment in self._failures.get(account_key, []) if moment > cutoff]
        if recent:
            self._failures[account_key] = recent
        else:
            self._failures.pop(account_key, None)
        return len(recent)
