"""Admin console commands, run against the real API on a temporary database."""

import pytest
from fastapi.testclient import TestClient

from cli.session_store import SessionStore
from tests.conftest import RunCli
from tests.test_bookings_api import Market


@pytest.fixture
def admin(
    sah: RunCli, client: TestClient, store: SessionStore, admin_headers: dict[str, str]
) -> RunCli:
    """The CLI logged in as an admin, on a market with one booking."""
    market = Market(client, admin_headers)
    market.book(market.customer("9876500001"))
    store.save_token(admin_headers["Authorization"].removeprefix("Bearer "))
    return sah


def test_an_admin_sees_the_platform(admin: RunCli) -> None:
    figures = admin("admin", "dashboard").output
    bookings = admin("admin", "bookings", "--status", "pending").output

    assert "Live services" in figures
    assert "Commission earned" in figures
    assert "Ceiling fan installation" in bookings
    assert "Ayesha Khan" in bookings
    assert "No bookings found." in admin("admin", "bookings", "--status", "completed").output


def test_an_admin_suspends_and_activates_an_account(admin: RunCli) -> None:
    providers = admin("admin", "users", "--role", "provider").output

    suspended = admin("admin", "suspend", "2", "--reason", "Fake documents")
    listed = admin("admin", "users", "-q", "9811111111").output
    activated = admin("admin", "activate", "2")
    log = admin("admin", "audit-log").output

    assert "provider (verified)" in providers
    assert "is suspended." in suspended.output
    assert "Suspended" in listed
    assert "is active again." in activated.output
    assert "Suspended account" in log
    assert "Fake documents" in log
    assert "Approved provider" in log
