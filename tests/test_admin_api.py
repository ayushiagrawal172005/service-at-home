import pytest
from fastapi.testclient import TestClient

from tests.conftest import error_of
from tests.test_bookings_api import Market

PROVIDER_EMAIL = "9811111111@example.com"  # the market's electrician


@pytest.fixture
def market(client: TestClient, admin_headers: dict[str, str]) -> Market:
    return Market(client, admin_headers)


def user_id_of(client: TestClient, admin: dict[str, str], email: str) -> int:
    found = client.get("/api/admin/users", params={"q": email}, headers=admin).json()
    user_id: int = found[0]["id"]
    return user_id


def actions(client: TestClient, admin: dict[str, str]) -> list[tuple[str, str]]:
    log = client.get("/api/admin/audit-log", headers=admin).json()
    return [(entry["action"], entry["details"]) for entry in log]


@pytest.mark.parametrize(
    "path",
    ["/api/admin/dashboard", "/api/admin/users", "/api/admin/bookings", "/api/admin/audit-log"],
)
def test_only_admins_open_the_console(market: Market, path: str) -> None:
    customer, _ = market.customer("9876500001")

    assert market.client.get(path, headers=customer).status_code == 403


def test_the_dashboard_counts_the_platform(
    market: Market, client: TestClient, admin_headers: dict[str, str]
) -> None:
    booking_id = market.book(market.customer("9876500001")).json()["id"]
    market.book(market.customer("9876500002"), hour=14)
    for action in ("accept", "start", "complete"):
        market.act(booking_id, action, market.provider)

    figures = client.get("/api/admin/dashboard", headers=admin_headers).json()

    assert figures == {
        "users": 4,  # the admin, the electrician and two customers
        "providers": 1,
        "verified_providers": 1,
        "pending_verifications": 0,
        "live_listings": 1,
        "bookings_by_status": {
            "pending": 1,
            "accepted": 0,
            "rejected": 0,
            "in_progress": 0,
            "completed": 1,
            "cancelled": 0,
        },
        "completed_value_paise": 49900,
        "commission_paise": 4990,
    }


def test_a_suspended_account_is_logged_out_kept_out_and_hidden(
    market: Market, client: TestClient, admin_headers: dict[str, str]
) -> None:
    provider_id = user_id_of(client, admin_headers, PROVIDER_EMAIL)
    login = {"identifier": PROVIDER_EMAIL, "password": "StrongPass1"}

    suspended = client.put(
        f"/api/admin/users/{provider_id}/suspend",
        json={"reason": "Fake documents"},
        headers=admin_headers,
    )
    while_suspended = (
        client.get("/api/auth/me", headers=market.provider).status_code,
        error_of(client.post("/api/auth/token", json=login))["message"],
        client.get("/api/services").json()["total"],
    )
    client.put(f"/api/admin/users/{provider_id}/activate", headers=admin_headers)

    assert suspended.json()["is_active"] is False
    assert suspended.json()["provider_status"] == "verified"
    assert while_suspended == (401, "This account is suspended. Please contact support.", 0)
    assert client.post("/api/auth/token", json=login).status_code == 200
    assert client.get("/api/services").json()["total"] == 1
    assert actions(client, admin_headers)[:2] == [
        ("user.activate", f"Ayesha Khan ({PROVIDER_EMAIL})"),  # every test account's name
        ("user.suspend", f"Ayesha Khan ({PROVIDER_EMAIL}) — Fake documents"),
    ]


def test_an_admin_cannot_suspend_themselves(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    own_id = user_id_of(client, admin_headers, "admin@example.com")

    response = client.put(f"/api/admin/users/{own_id}/suspend", headers=admin_headers)

    assert response.status_code == 422
    assert error_of(response)["message"] == "You cannot suspend your own account."


@pytest.mark.usefixtures("market")
@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ({}, ["9811111111@example.com", "admin@example.com"]),  # newest first
        ({"role": "provider"}, ["9811111111@example.com"]),
        ({"role": "admin"}, ["admin@example.com"]),
        ({"q": "98111"}, ["9811111111@example.com"]),  # part of a mobile number
    ],
)
def test_admins_find_accounts(
    client: TestClient, admin_headers: dict[str, str], query: dict[str, str], expected: list[str]
) -> None:
    found = client.get("/api/admin/users", params=query, headers=admin_headers).json()

    assert [account["email"] for account in found] == expected


def test_admin_actions_are_recorded_in_the_audit_log(
    market: Market, client: TestClient, admin_headers: dict[str, str]
) -> None:
    booking_id = market.book(market.customer("9876500001")).json()["id"]

    cancelled = client.put(
        f"/api/bookings/{booking_id}/cancel",
        json={"reason": "Customer called support"},
        headers=admin_headers,
    )

    assert cancelled.json()["viewer"] == "admin"
    assert actions(client, admin_headers) == [
        ("booking.cancel", f"#{booking_id} Ceiling fan installation — Customer called support"),
        ("provider.approve", "Ravi Electricals"),
        ("category.create", "Electricians"),
        ("category.create", "Home Repair"),
    ]


def test_admins_see_every_booking(
    market: Market, client: TestClient, admin_headers: dict[str, str]
) -> None:
    first = market.book(market.customer("9876500001")).json()["id"]
    market.book(market.customer("9876500002"), hour=14)
    market.act(first, "reject", market.provider)

    everything = client.get("/api/admin/bookings", headers=admin_headers).json()
    rejected = client.get(
        "/api/admin/bookings", params={"status": "rejected"}, headers=admin_headers
    ).json()

    assert len(everything) == 2
    assert [booking["id"] for booking in rejected] == [first]
    assert rejected[0]["provider_earning_paise"] == 44910
    assert rejected[0]["actions"] == []
