"""The account commands, run against the real API on a temporary database."""

from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner, Result

from cli.api_client import ApiClient, ApiError
from cli.main import CliContext, app
from cli.session_store import SessionStore

type RunCli = Callable[..., Result]

SIGN_UP_ANSWERS = "Ayesha Khan\nayesha@example.com\n9876543210\nJaipur\nStrongPass1\nStrongPass1\n"


@pytest.fixture
def store(tmp_path: Path) -> SessionStore:
    return SessionStore(tmp_path / "cli")


@pytest.fixture
def sah(client: TestClient, store: SessionStore) -> RunCli:
    def run(*args: str, answers: str | None = None) -> Result:
        # Sends the CLI's requests straight to the in-memory app instead of the network.
        api = ApiClient(store.api_url, token=store.token, transport=client._transport)
        return CliRunner().invoke(
            app, list(args), obj=CliContext(store=store, api=api), input=answers
        )

    return run


def test_signup_asks_for_details_and_logs_in(sah: RunCli, store: SessionStore) -> None:
    result = sah("signup", answers=SIGN_UP_ANSWERS)

    assert result.exit_code == 0, result.output
    assert "Welcome, Ayesha Khan!" in result.output
    assert store.token is not None


def test_whoami_shows_the_logged_in_account(sah: RunCli) -> None:
    sah("signup", answers=SIGN_UP_ANSWERS)

    result = sah("whoami")

    assert "Ayesha Khan" in result.output
    assert "+91 9876543210" in result.output


def test_whoami_explains_how_to_log_in(sah: RunCli) -> None:
    result = sah("whoami")

    assert result.exit_code == 1
    assert "sah login" in result.output


def test_login_with_mobile_number(sah: RunCli, store: SessionStore) -> None:
    sah("signup", answers=SIGN_UP_ANSWERS)
    store.forget_token()

    result = sah("login", "--identifier", "+91 98765 43210", answers="StrongPass1\n")

    assert "Logged in as Ayesha Khan" in result.output
    assert store.token is not None


def test_login_with_wrong_password_shows_the_server_message(sah: RunCli) -> None:
    sah("signup", answers=SIGN_UP_ANSWERS)

    result = sah("login", "--identifier", "ayesha@example.com", "--password", "WrongPass1")

    assert isinstance(result.exception, ApiError)
    assert "incorrect" in str(result.exception)


def test_logout_forgets_the_token(sah: RunCli, store: SessionStore) -> None:
    sah("signup", answers=SIGN_UP_ANSWERS)

    result = sah("logout")

    assert "Logged out" in result.output
    assert store.token is None


def test_change_password_keeps_the_cli_logged_in(sah: RunCli) -> None:
    sah("signup", answers=SIGN_UP_ANSWERS)

    result = sah("change-password", answers="StrongPass1\nNewStrongPass2\nNewStrongPass2\n")

    assert "Password changed" in result.output
    assert "Ayesha Khan" in sah("whoami").output
