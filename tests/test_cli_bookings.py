"""Booking commands, run against the real API on a temporary database."""

import json
from datetime import datetime, time, timedelta

import pytest
from fastapi.testclient import TestClient

from backend.modules.availability.domain import IST
from tests.conftest import SIGN_UP_ANSWERS, RunCli
from tests.test_cli_listings import FAN_ANSWERS, PROVIDER_ANSWERS, approve

EVERY_DAY_9_TO_6 = "09:00-18:00\n" * 7 + "\n\n"
CUSTOMER_ANSWERS = "Imran Shah\nimran@example.com\n9876500001\nJaipur\nStrongPass1\nStrongPass1\n"
HOME = [
    "--label", "Home", "--line1", "Flat 4, Shanti Apartments", "--line2", "",
    "--city", "Jaipur", "--state", "Rajasthan", "--pincode", "302001",
]  # fmt: skip


def next_week_at_ten() -> str:
    """10:00 in India a week from now, in this computer's time, as `sah book` takes it."""
    day = datetime.now(IST).date() + timedelta(days=7)
    return datetime.combine(day, time(10), tzinfo=IST).astimezone().strftime("%Y-%m-%d %H:%M")


@pytest.fixture
def customer(sah: RunCli, client: TestClient, admin_headers: dict[str, str]) -> RunCli:
    """A verified electrician working 9 to 6 every day, and a customer logged in."""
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
    sah("provider", "hours", "set", answers=EVERY_DAY_9_TO_6)
    approve(client, admin_headers)
    sah("logout")
    sah("signup", answers=CUSTOMER_ANSWERS)
    return sah


def test_a_customer_books_and_the_provider_accepts(customer: RunCli) -> None:
    customer("address", "add", *HOME)

    booked = customer("book", "1", "--start", next_week_at_ten(), answers="\ny\n")
    mine = customer("bookings").output
    customer("logout")
    customer("login", "--identifier", "ayesha@example.com", "--password", "StrongPass1")
    requests = customer("bookings", "--as", "provider").output
    accepted = customer("booking", "accept", "1")
    details = customer("booking", "show", "1").output

    assert "₹499" in booked.output
    assert "Booking request sent (ID 1)" in booked.output
    assert "Pending" in mine
    assert "Imran Shah" in requests
    assert "₹449.10" in requests  # what the provider earns
    assert "Booking 1 is now accepted." in accepted.output
    assert "Accepted by the provider" in details
    assert "sah booking start 1" in details


def test_bookings_print_json_for_scripts(customer: RunCli) -> None:
    customer("address", "add", *HOME)
    customer("book", "1", "--start", next_week_at_ten(), answers="\ny\n")

    mine = json.loads(customer("bookings", "--json").output)
    booking = json.loads(customer("booking", "show", "1", "--json").output)

    assert [found["id"] for found in mine] == [1]
    assert booking["status"] == "pending"
    assert booking["total_paise"] == 49900
    assert booking["actions"] == ["cancel"]


def test_nothing_is_booked_unless_the_customer_confirms(customer: RunCli) -> None:
    customer("address", "add", *HOME)

    result = customer("book", "1", "--start", next_week_at_ten(), answers="\nn\n")

    assert "Nothing was booked." in result.output
    assert "No bookings yet." in customer("bookings").output


def test_a_customer_needs_an_address_to_book(customer: RunCli) -> None:
    result = customer("book", "1", "--start", next_week_at_ten())

    assert result.exit_code == 1
    assert "sah address add" in result.output
