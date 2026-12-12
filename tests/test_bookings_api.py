from datetime import datetime, time, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.modules.availability.domain import IST
from tests.conftest import as_bearer, bearer_token, error_of, sign_up
from tests.test_listings_api import approve, create, fan_installation, new_provider

EVERY_DAY_9_TO_6 = {
    "hours": [{"weekday": day, "starts": "09:00", "ends": "18:00"} for day in range(7)]
}
HOME = {
    "label": "Home",
    "line1": "Flat 4, Shanti Apartments",
    "city": "Jaipur",
    "state": "Rajasthan",
    "pincode": "302001",
}


def next_week_at(hour: int) -> str:
    day = datetime.now(IST).date() + timedelta(days=7)
    return datetime.combine(day, time(hour), tzinfo=IST).isoformat()


class Market:
    """A verified electrician with one fixed-price listing, working 9 to 6 every day."""

    def __init__(self, client: TestClient, admin: dict[str, str]) -> None:
        self.client = client
        parent = client.post("/api/admin/categories", json={"name": "Home Repair"}, headers=admin)
        electricians = client.post(
            "/api/admin/categories",
            json={"name": "Electricians", "parent_id": parent.json()["id"]},
            headers=admin,
        )
        self.provider, provider_id = new_provider(client, "Ravi Electricals", "9811111111")
        listing = fan_installation(electricians.json()["id"])
        self.listing_id = create(client, self.provider, listing)
        client.put("/api/providers/availability", json=EVERY_DAY_9_TO_6, headers=self.provider)
        approve(client, admin, provider_id)

    def customer(self, phone: str) -> tuple[dict[str, str], int]:
        """A customer's bearer headers and saved address ID."""
        email = f"{phone}@example.com"
        sign_up(self.client, email=email, phone=phone)
        self.client.cookies.clear()
        headers = as_bearer(bearer_token(self.client, email, "StrongPass1"))
        address = self.client.post("/api/users/addresses", json=HOME, headers=headers).json()
        return headers, address["id"]

    def book(self, customer: tuple[dict[str, str], int], hour: int = 10, **changes: Any) -> Any:
        headers, address_id = customer
        body = {
            "listing_id": self.listing_id,
            "starts_at": next_week_at(hour),
            "address_id": address_id,
            "notes": "Please bring a ladder.",
        } | changes
        return self.client.post("/api/bookings", json=body, headers=headers)

    def act(self, booking_id: int, action: str, headers: dict[str, str]) -> Any:
        return self.client.put(f"/api/bookings/{booking_id}/{action}", headers=headers)


@pytest.fixture
def market(client: TestClient, admin_headers: dict[str, str]) -> Market:
    return Market(client, admin_headers)


def test_a_customer_books_and_the_provider_carries_it_out(market: Market) -> None:
    customer = market.customer("9876500001")

    requested = market.book(customer)
    booking_id = requested.json()["id"]
    for action in ("accept", "start", "complete"):
        assert market.act(booking_id, action, market.provider).status_code == 200
    seen_by_customer = market.client.get(f"/api/bookings/{booking_id}", headers=customer[0])
    seen_by_provider = market.client.get("/api/bookings?as=provider", headers=market.provider)

    assert requested.status_code == 201
    assert requested.json()["status"] == "pending"
    assert requested.json()["total_paise"] == 49900
    assert requested.json()["actions"] == ["cancel"]
    assert seen_by_customer.json()["status"] == "completed"
    assert seen_by_customer.json()["provider_earning_paise"] is None
    assert [event["to_status"] for event in seen_by_customer.json()["events"]] == [
        "pending",
        "accepted",
        "in_progress",
        "completed",
    ]
    assert seen_by_provider.json()[0]["provider_earning_paise"] == 44910  # after 10% commission
    assert seen_by_provider.json()[0]["customer_name"] == "Ayesha Khan"


def test_the_provider_cannot_be_booked_twice_for_the_same_time(market: Market) -> None:
    first = market.book(market.customer("9876500001")).json()["id"]
    second = market.book(market.customer("9876500002")).json()["id"]  # pending may overlap

    market.act(first, "accept", market.provider)
    accepting_second = market.act(second, "accept", market.provider)
    third = market.book(market.customer("9876500003"))
    back_to_back = market.book(market.customer("9876500004"), hour=11)

    assert accepting_second.status_code == 409
    assert third.status_code == 409
    assert error_of(third)["field"] == "starts_at"
    assert back_to_back.status_code == 201


def test_a_booking_keeps_the_price_agreed_when_the_listing_changes(
    market: Market, client: TestClient
) -> None:
    booking_id = market.book(market.customer("9876500001")).json()["id"]
    listing = client.get(f"/api/services/{market.listing_id}").json()
    changed = fan_installation(listing["category"]["id"], price_paise=59900, title="Fan fitting")
    client.put(f"/api/services/{market.listing_id}", json=changed, headers=market.provider)

    booking = client.get(f"/api/bookings/{booking_id}", headers=market.provider).json()

    assert (booking["service_title"], booking["total_paise"]) == ("Ceiling fan installation", 49900)


@pytest.mark.parametrize(
    ("hour", "changes", "field"),
    [
        (20, {}, "starts_at"),  # after working hours
        (10, {"address_id": 999}, None),  # not one of the customer's addresses
    ],
)
def test_a_booking_the_provider_cannot_take_is_refused(
    market: Market, hour: int, changes: dict[str, Any], field: str | None
) -> None:
    response = market.book(market.customer("9876500001"), hour=hour, **changes)

    assert response.status_code in (404, 422)
    assert error_of(response)["field"] == field


def test_a_provider_cannot_book_their_own_service(market: Market, client: TestClient) -> None:
    address = client.post("/api/users/addresses", json=HOME, headers=market.provider).json()

    response = market.book((market.provider, address["id"]))

    assert response.status_code == 422
    assert error_of(response)["field"] == "listing_id"


def test_only_people_involved_see_a_booking_and_only_the_provider_accepts_it(
    market: Market, client: TestClient
) -> None:
    customer = market.customer("9876500001")
    booking_id = market.book(customer).json()["id"]
    stranger, _ = market.customer("9876500002")

    assert client.get(f"/api/bookings/{booking_id}", headers=stranger).status_code == 404
    assert market.act(booking_id, "cancel", stranger).status_code == 404
    assert market.act(booking_id, "accept", customer[0]).status_code == 403


def test_bookings_are_listed_by_status(market: Market, client: TestClient) -> None:
    customer = market.customer("9876500001")
    cancelled = market.book(customer, hour=10).json()["id"]
    market.book(customer, hour=14)
    reason = {"reason": "Plans changed"}
    client.put(f"/api/bookings/{cancelled}/cancel", json=reason, headers=customer[0])

    listed = client.get("/api/bookings?status=pending", headers=customer[0]).json()
    history = client.get(f"/api/bookings/{cancelled}", headers=customer[0]).json()["events"]

    assert [datetime.fromisoformat(booking["starts_at"]) for booking in listed] == [
        datetime.fromisoformat(next_week_at(14))
    ]
    assert history[-1] | {"at": None} == {
        "from_status": "pending",
        "to_status": "cancelled",
        "party": "customer",
        "note": "Plans changed",
        "at": None,
    }


def test_only_providers_have_bookings_made_with_them(market: Market, client: TestClient) -> None:
    customer, _ = market.customer("9876500001")

    response = client.get("/api/bookings?as=provider", headers=customer)

    assert response.status_code == 403
