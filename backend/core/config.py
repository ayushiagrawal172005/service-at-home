"""Application settings, read once from environment variables or a .env file."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATABASE_URL = f"sqlite:///{(PROJECT_ROOT / 'service_at_home.db').as_posix()}"
DEVELOPMENT_SECRET_KEY = "development-only-secret-key-never-use-in-production"
MIN_SECRET_KEY_LENGTH = 32


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str = DEVELOPMENT_SECRET_KEY
    is_production: bool = False
    password_hash_rounds: int = 12

    def __post_init__(self) -> None:
        if self.is_production and not self._has_strong_secret_key():
            raise ValueError(
                f"Set SECRET_KEY to a random value of at least {MIN_SECRET_KEY_LENGTH} "
                "characters before running in production."
            )

    @classmethod
    def from_environment(cls) -> "Settings":
        load_dotenv(PROJECT_ROOT / ".env")
        return cls(
            database_url=os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL),
            secret_key=os.getenv("SECRET_KEY", DEVELOPMENT_SECRET_KEY),
            is_production=os.getenv("APP_ENV") == "production",
        )

    def _has_strong_secret_key(self) -> bool:
        return (
            self.secret_key != DEVELOPMENT_SECRET_KEY
            and len(self.secret_key) >= MIN_SECRET_KEY_LENGTH
        )
