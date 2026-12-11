from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app

NEW_ACCOUNT = {
    "full_name": "Ayesha Khan",
    "email": "ayesha@example.com",
    "phone": "9876543210",
    "city": "Jaipur",
    "password": "StrongPass1",
}


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    database_url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    return Settings(database_url=database_url, password_hash_rounds=4)  # fast hashing in tests


@pytest.fixture
def client(settings: Settings) -> TestClient:
    app = create_app(settings)
    app.state.database.migrate()
    return TestClient(app)
