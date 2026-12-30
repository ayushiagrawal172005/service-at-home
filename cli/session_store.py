"""Remembers CLI settings and the login token between runs."""

import json
import os
from pathlib import Path

DEFAULT_API_URL = "http://127.0.0.1:8000"


class SessionStore:
    """Keeps settings in a small JSON file in the user's home folder."""

    def __init__(self, directory: Path) -> None:
        self._file = directory / "session.json"

    @classmethod
    def default(cls) -> "SessionStore":
        return cls(Path(os.getenv("SAH_HOME", Path.home() / ".service-at-home")))

    @property
    def api_url(self) -> str:
        return self._read().get("api_url", DEFAULT_API_URL)

    @property
    def token(self) -> str | None:
        return self._read().get("token")

    def save_api_url(self, url: str) -> None:
        self._update(api_url=url.rstrip("/"))

    def save_token(self, token: str) -> None:
        self._update(token=token)

    def forget_token(self) -> None:
        settings = self._read()
        settings.pop("token", None)
        self._write(settings)

    def _update(self, **changes: str) -> None:
        self._write(self._read() | changes)

    def _read(self) -> dict[str, str]:
        if not self._file.exists():
            return {}
        settings: dict[str, str] = json.loads(self._file.read_text(encoding="utf-8"))
        return settings

    def _write(self, settings: dict[str, str]) -> None:
        self._file.parent.mkdir(parents=True, exist_ok=True)
        self._file.write_text(json.dumps(settings, indent=2), encoding="utf-8")
        self._file.chmod(0o600)  # only the owner may read the login token
