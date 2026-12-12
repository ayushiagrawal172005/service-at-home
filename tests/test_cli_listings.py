"""Listing and search commands, run against the real API on a temporary database."""

import pytest
from fastapi.testclient import TestClient

from cli.api_client import ApiError
from cli.commands.catalog import duration_text, rupees
from cli.session_store import SessionStore
from tests.conftest import SIGN_UP_ANSWERS, RunCli

PROVIDER_ANSWERS = (
    "Ravi Electricals\nLicensed electrician\n8\nJaipur\nWiring and repairs for homes.\n"
)
# Category, title, description, pricing, price, minutes, and Enter for the profile's city.
FAN_ANSWERS = "2\nCeiling fan installation\nFitting a fan, with wiring checks.\nfixed\n499\n60\n\n"


@pytest.fixture
def provider(
    sah: RunCli, client: TestClient, store: SessionStore, admin_headers: dict[str, str]
) -> RunCli:
    """A provider with one fixed-price service, waiting for verification."""
    parent = client.post(
        "/api/admin/categories", json={"name": "Home Repair"}, headers=admin_headers
    )
    client.post(
        "/api/admin/categories",
        json={"name": "Electricians", "parent_id": parent.json()["id"]},
        headers=admin_headers,
    )
    sah("signup", answers=SIGN_UP_ANSWERS)
    sah("provider", "setup", answers=PROVIDER_ANSWERS)
    sah("provider", "add-listing", answers=FAN_ANSWERS)
    return sah


def approve(client: TestClient, admin_headers: dict[str, str]) -> None:
    client.put("/api/admin/providers/1/verify", json={"decision": "approve"}, headers=admin_headers)


def test_a_new_service_waits_for_verification(provider: RunCli) -> None:
    listings = provider("provider", "listings").output

    assert "Ceiling fan installation" in listings
    assert "Not yet" in listings
    assert "No services match" in provider("search").output


def test_customers_find_and_view_a_verified_providers_service(
    provider: RunCli, client: TestClient, admin_headers: dict[str, str]
) -> None:
    approve(client, admin_headers)

    found = provider("search", "-q", "fan", "--city", "jaipur").output
    details = provider("show", "1").output

    assert "Ceiling fan installation" in found
    assert "₹499 for the job" in found
    assert "Takes about 1 hour" in details
    assert "Ravi Electricals" in details
    assert "Ceiling fan installation" in provider("provider", "view", "1").output


def test_a_provider_edits_and_removes_a_service(
    provider: RunCli, client: TestClient, admin_headers: dict[str, str]
) -> None:
    approve(client, admin_headers)
    provider(
        "provider", "add-listing", "--category", "2", "--title", "Electrician by the hour",
        "--description", "Any electrical repair, billed by the hour.", "--type", "hourly",
        "--price", "250", "--min", "1", "--max", "6", "--city", "Jaipur",
    )  # fmt: skip

    edited = provider("provider", "edit-listing", "2", "--price", "300")
    removed = provider("provider", "remove-listing", "1")

    assert "Service updated" in edited.output
    assert "Service removed" in removed.output
    results = provider("search").output
    assert "₹300 / hour" in results
    assert "Ceiling fan installation" not in results


def test_a_customer_sees_the_price_before_booking(
    provider: RunCli, client: TestClient, admin_headers: dict[str, str]
) -> None:
    approve(client, admin_headers)
    provider(
        "provider", "add-listing", "--category", "2", "--title", "Electrician by the hour",
        "--description", "Any electrical repair, billed by the hour.", "--type", "hourly",
        "--price", "250", "--min", "2", "--max", "6", "--city", "Jaipur",
    )  # fmt: skip

    priced = provider("quote", "2", "--start", "2026-12-20 10:00", "--units", "3")
    too_long = provider("quote", "2", "--start", "2026-12-20 10:00", "--units", "8")

    assert "3 hours × ₹250" in priced.output
    assert "Total" in priced.output
    assert "₹750" in priced.output
    assert "20 Dec 2026, 10:00 AM to 20 Dec 2026, 01:00 PM" in priced.output
    assert isinstance(too_long.exception, ApiError)
    assert str(too_long.exception) == "Book between 2 and 6 hours."


def test_prices_are_written_the_indian_way() -> None:
    assert rupees(12345678) == "₹1,23,456.78"
    assert rupees(49900) == "₹499"
    assert duration_text(90) == "1 hour 30 minutes"
