import os
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from typer.testing import CliRunner, Result

from backend.core.config import Settings
from backend.main import create_app
from backend.modules.users.domain import Email
from backend.modules.users.repository import UserRepository
from cli.api_client import ApiClient
from cli.main import CliContext
from cli.main import app as cli_app
from cli.session_store import SessionStore

type RunCli = Callable[..., Result]

NEW_ACCOUNT = {
    "full_name": "Ayesha Khan",
    "email": "ayesha@example.com",
    "phone": "9876543210",
    "city": "Jaipur",
    "password": "StrongPass1",
}
WEB_HEADERS = {"X-CSRF-Protection": "1"}
SIGN_UP_ANSWERS = "Ayesha Khan\nayesha@example.com\n9876543210\nJaipur\nStrongPass1\nStrongPass1\n"

# A PostgreSQL URL runs the suite on PostgreSQL; each test then starts from an empty schema.
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    if TEST_DATABASE_URL:
        empty_schema(TEST_DATABASE_URL)
        database_url = TEST_DATABASE_URL
    else:
        database_url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    return Settings(database_url=database_url, password_hash_rounds=4)  # fast hashing in tests


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)
    app.state.database.migrate()
    yield TestClient(app)
    app.state.database.close()


@pytest.fixture
def store(tmp_path: Path) -> SessionStore:
    return SessionStore(tmp_path / "cli")


@pytest.fixture
def sah(client: TestClient, store: SessionStore) -> RunCli:
    """Runs a `sah` command against the in-memory API instead of the network."""

    def run(*args: str, answers: str | None = None) -> Result:
        api = ApiClient(store.api_url, token=store.token, transport=client._transport)
        context = CliContext(store=store, api=api)
        return CliRunner().invoke(cli_app, list(args), obj=context, input=answers)

    return run


@pytest.fixture
def admin_headers(client: TestClient) -> dict[str, str]:
    """Bearer headers for an administrator account."""
    sign_up(client, email="admin@example.com", phone="9000000001")
    with client.app.state.database.transaction() as session:  # type: ignore[attr-defined]
        admin = UserRepository(session).find_by_login(Email("admin@example.com"))
        assert admin is not None
        admin.grant_admin()
    client.cookies.clear()
    return as_bearer(bearer_token(client, "admin@example.com", "StrongPass1"))


def empty_schema(database_url: str) -> None:
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    engine.dispose()


def sign_up(client: TestClient, **changes: str) -> httpx.Response:
    """Opens an account and keeps its web session cookie in the client."""
    return client.post("/api/auth/register", json=NEW_ACCOUNT | changes, headers=WEB_HEADERS)


def bearer_token(client: TestClient, identifier: str, password: str) -> str:
    response = client.post("/api/auth/token", json={"identifier": identifier, "password": password})
    assert response.status_code == 200
    token: str = response.json()["access_token"]
    return token


def as_bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def error_of(response: httpx.Response) -> dict[str, Any]:
    error: dict[str, Any] = response.json()["error"]
    return error
