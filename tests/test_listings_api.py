from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import as_bearer, bearer_token, error_of, sign_up

PROVIDER_DETAILS = {
    "title": "Licensed electrician",
    "bio": "Wiring, fittings and repairs for homes and shops.",
    "years_experience": 8,
    "city": "Jaipur",
}


@pytest.fixture
def categories(client: TestClient, admin_headers: dict[str, str]) -> dict[str, int]:
    """Two categories with one service each; returns the services' IDs by slug."""
    ids = {}
    for parent_name, name in [("Home Repair", "Electricians"), ("Healthcare", "Home nurses")]:
        parent = client.post(
            "/api/admin/categories", json={"name": parent_name}, headers=admin_headers
        )
        child = client.post(
            "/api/admin/categories",
            json={"name": name, "parent_id": parent.json()["id"]},
            headers=admin_headers,
        )
        ids[child.json()["slug"]] = child.json()["id"]
    return ids


def new_provider(
    client: TestClient, name: str, phone: str, years: int = 8
) -> tuple[dict[str, str], int]:
    """A provider waiting for verification: their bearer headers and provider ID."""
    email = f"{phone}@example.com"
    sign_up(client, email=email, phone=phone)
    client.cookies.clear()
    headers = as_bearer(bearer_token(client, email, "StrongPass1"))
    profile = PROVIDER_DETAILS | {"display_name": name, "years_experience": years}
    provider = client.post("/api/providers/profile", json=profile, headers=headers).json()
    return headers, provider["id"]


def approve(client: TestClient, admin: dict[str, str], provider_id: int) -> None:
    response = client.put(
        f"/api/admin/providers/{provider_id}/verify", json={"decision": "approve"}, headers=admin
    )
    assert response.status_code == 200


def fan_installation(category_id: int, **changes: Any) -> dict[str, Any]:
    return {
        "category_id": category_id,
        "title": "Ceiling fan installation",
        "description": "Fitting a new ceiling fan, including wiring checks.",
        "pricing_model": "fixed",
        "price_paise": 49900,
        "duration_minutes": 60,
        "city": "Jaipur",
    } | changes


def nursing_shift(category_id: int, **changes: Any) -> dict[str, Any]:
    return {
        "category_id": category_id,
        "title": "Home nurse by the hour",
        "description": "Injections, dressing and post-surgery care at home.",
        "pricing_model": "hourly",
        "price_paise": 25000,
        "min_units": 4,
        "max_units": 12,
        "city": "Udaipur",
    } | changes


def create(client: TestClient, headers: dict[str, str], listing: dict[str, Any]) -> int:
    response = client.post("/api/services", json=listing, headers=headers)
    assert response.status_code == 201, response.json()
    listing_id: int = response.json()["id"]
    return listing_id


def titles(client: TestClient, query: str = "") -> list[str]:
    return [item["title"] for item in client.get(f"/api/services?{query}").json()["items"]]


@pytest.fixture
def market(
    client: TestClient, admin_headers: dict[str, str], categories: dict[str, int]
) -> dict[str, str]:
    """A verified electrician in Jaipur and a verified nurse in Udaipur, one listing each."""
    electrician, electrician_id = new_provider(client, "Ravi Electricals", "9811111111", years=8)
    nurse, nurse_id = new_provider(client, "Meera Home Care", "9822222222", years=15)
    create(client, electrician, fan_installation(categories["electricians"]))
    create(client, nurse, nursing_shift(categories["home-nurses"]))
    approve(client, admin_headers, electrician_id)
    approve(client, admin_headers, nurse_id)
    return electrician


def test_a_listing_appears_only_once_its_provider_is_verified(
    client: TestClient, admin_headers: dict[str, str], categories: dict[str, int]
) -> None:
    headers, provider_id = new_provider(client, "Ravi Electricals", "9811111111")
    listing_id = create(client, headers, fan_installation(categories["electricians"]))
    before = (titles(client), client.get(f"/api/services/{listing_id}").status_code)
    own = client.get("/api/services/mine", headers=headers).json()

    approve(client, admin_headers, provider_id)
    shown = client.get(f"/api/services/{listing_id}")

    assert before == ([], 404)
    assert own[0]["is_visible"] is False
    assert titles(client) == ["Ceiling fan installation"]
    assert shown.json()["provider"]["display_name"] == "Ravi Electricals"


@pytest.mark.usefixtures("market")
@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("q=electric", ["Ceiling fan installation"]),  # matches the category name
        ("q=dressing", ["Home nurse by the hour"]),
        ("category=home-repair", ["Ceiling fan installation"]),  # a parent category
        ("category=home-nurses", ["Home nurse by the hour"]),
        ("city=udaipur", ["Home nurse by the hour"]),
        ("min_price_paise=30000", ["Ceiling fan installation"]),
        ("max_price_paise=30000", ["Home nurse by the hour"]),
        ("pricing_model=fixed", ["Ceiling fan installation"]),
        ("q=50%25", []),  # % is searched for, not a wildcard
    ],
)
def test_search_filters(client: TestClient, query: str, expected: list[str]) -> None:
    assert titles(client, query) == expected


@pytest.mark.usefixtures("market")
@pytest.mark.parametrize(
    ("sort", "first"),
    [
        ("price_low", "Home nurse by the hour"),
        ("price_high", "Ceiling fan installation"),
        ("experience", "Home nurse by the hour"),
        ("newest", "Home nurse by the hour"),
    ],
)
def test_search_sorting(client: TestClient, sort: str, first: str) -> None:
    assert titles(client, f"sort={sort}")[0] == first


@pytest.mark.usefixtures("market")
def test_search_reports_how_many_pages_there_are(client: TestClient) -> None:
    results = client.get("/api/services?page=2").json()

    assert results["total"] == 2
    assert results["pages"] == 1
    assert results["items"] == []


def test_only_providers_can_create_listings(client: TestClient, categories: dict[str, int]) -> None:
    sign_up(client, email="customer@example.com", phone="9833333333")
    client.cookies.clear()
    customer = as_bearer(bearer_token(client, "customer@example.com", "StrongPass1"))

    response = client.post(
        "/api/services", json=fan_installation(categories["electricians"]), headers=customer
    )

    assert response.status_code == 403


def test_someone_elses_listing_cannot_be_changed(
    client: TestClient, market: dict[str, str], categories: dict[str, int]
) -> None:
    stranger, _ = new_provider(client, "Another Provider", "9844444444")

    response = client.put(
        "/api/services/1",
        json=fan_installation(categories["electricians"], price_paise=100),
        headers=stranger,
    )

    assert response.status_code == 404


def test_a_removed_listing_leaves_search_but_stays_with_its_provider(
    client: TestClient, market: dict[str, str]
) -> None:
    response = client.delete("/api/services/1", headers=market)

    assert response.status_code == 204
    assert titles(client) == ["Home nurse by the hour"]
    assert client.get("/api/services/mine", headers=market).json()[0]["is_active"] is False


def test_a_provider_pauses_and_resumes_a_listing(
    client: TestClient, market: dict[str, str], categories: dict[str, int]
) -> None:
    listing = fan_installation(categories["electricians"])
    client.put("/api/services/1", json=listing | {"is_active": False}, headers=market)
    paused = titles(client)

    client.put("/api/services/1", json=listing | {"price_paise": 59900}, headers=market)

    assert "Ceiling fan installation" not in paused
    assert client.get("/api/services/1").json()["price_paise"] == 59900


def test_disabling_a_category_hides_its_listings(
    client: TestClient, admin_headers: dict[str, str], market: dict[str, str]
) -> None:
    home_repair = {"name": "Home Repair", "description": "", "sort_order": 1}
    client.put(
        "/api/admin/categories/1",
        json=home_repair | {"is_active": False, "commission_bps": None},
        headers=admin_headers,
    )

    assert titles(client) == ["Home nurse by the hour"]


def test_limits_that_do_not_fit_are_explained(
    client: TestClient, market: dict[str, str], categories: dict[str, int]
) -> None:
    response = client.post(
        "/api/services",
        json=nursing_shift(categories["home-nurses"], min_units=8, max_units=4),
        headers=market,
    )

    assert response.status_code == 422
    assert error_of(response)["field"] == "max_units"


def listing_id_of(client: TestClient, title: str) -> int:
    found = client.get("/api/services").json()["items"]
    return next(item["id"] for item in found if item["title"] == title)


def test_anyone_can_see_the_full_price_before_booking(
    client: TestClient, market: dict[str, str]
) -> None:
    client.cookies.clear()
    response = client.post(
        "/api/bookings/quote",
        json={
            "listing_id": listing_id_of(client, "Home nurse by the hour"),
            "starts_at": "2026-12-20T10:00:00+05:30",
            "units": 12,
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "units": 12,
        "unit_price_paise": 25000,
        "lines": [{"label": "12 hours × ₹250", "amount_paise": 300000}],
        "total_paise": 300000,
        "starts_at": "2026-12-20T10:00:00+05:30",
        "ends_at": "2026-12-20T22:00:00+05:30",
    }


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"units": 13}, "units"),
        ({"starts_at": "2026-12-20T10:00:00"}, "starts_at"),  # a time without its time zone
    ],
)
def test_a_quote_that_cannot_be_booked_is_refused(
    client: TestClient, market: dict[str, str], changes: dict[str, Any], field: str
) -> None:
    request = {
        "listing_id": listing_id_of(client, "Home nurse by the hour"),
        "starts_at": "2026-12-20T10:00:00+05:30",
        "units": 4,
    }

    response = client.post("/api/bookings/quote", json=request | changes)

    assert response.status_code == 422
    assert error_of(response)["field"] == field


def test_a_hidden_listing_cannot_be_quoted(client: TestClient, categories: dict[str, int]) -> None:
    headers, _ = new_provider(client, "Ravi Electricals", "9811111111")
    listing_id = create(client, headers, fan_installation(categories["electricians"]))

    response = client.post(
        "/api/bookings/quote",
        json={"listing_id": listing_id, "starts_at": "2026-12-20T10:00:00+05:30"},
    )

    assert response.status_code == 404
