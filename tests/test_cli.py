from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner, Result

from cli.api_client import ApiClient, ApiError
from cli.main import CliContext, app
from cli.session_store import DEFAULT_API_URL, SessionStore

runner = CliRunner()


def run_cli(store: SessionStore, handler: httpx.MockTransport, *args: str) -> Result:
    api = ApiClient(store.api_url, transport=handler)
    return runner.invoke(app, list(args), obj=CliContext(store=store, api=api))


def health_server(body: dict[str, str]) -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(200, json=body))


def unreachable_server() -> httpx.MockTransport:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    return httpx.MockTransport(refuse)


@pytest.fixture
def store(tmp_path: Path) -> SessionStore:
    return SessionStore(tmp_path)


def test_status_reports_a_healthy_server(store: SessionStore) -> None:
    result = run_cli(store, health_server({"status": "ok", "database": "up"}), "status")

    assert result.exit_code == 0
    assert "Server is running" in result.output


def test_status_warns_when_the_database_is_down(store: SessionStore) -> None:
    result = run_cli(store, health_server({"status": "degraded", "database": "down"}), "status")

    assert "database is down" in result.output


def test_status_explains_how_to_start_an_unreachable_server(store: SessionStore) -> None:
    result = run_cli(store, unreachable_server(), "status")

    assert isinstance(result.exception, ApiError)
    assert "sah-server run" in str(result.exception)


def test_config_shows_the_default_server_address(store: SessionStore) -> None:
    result = run_cli(store, unreachable_server(), "config")

    assert DEFAULT_API_URL in result.output


def test_config_saves_a_new_server_address(store: SessionStore) -> None:
    run_cli(store, unreachable_server(), "config", "--api-url", "https://api.example.com/")

    assert store.api_url == "https://api.example.com"
