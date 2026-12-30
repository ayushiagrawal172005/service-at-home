from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app


def check_health(database_url: str) -> dict[str, str]:
    client = TestClient(create_app(Settings(database_url=database_url, password_hash_rounds=4)))
    response = client.get("/api/health")
    assert response.status_code == 200
    report: dict[str, str] = response.json()
    return report


def test_health_is_ok_when_database_is_reachable(tmp_path: Path) -> None:
    report = check_health(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")

    assert report == {"status": "ok", "database": "up"}


def test_health_is_degraded_when_database_is_unreachable(tmp_path: Path) -> None:
    report = check_health(f"sqlite:///{(tmp_path / 'missing-folder' / 'test.db').as_posix()}")

    assert report == {"status": "degraded", "database": "down"}
