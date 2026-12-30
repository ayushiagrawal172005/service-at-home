from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.users.mapping import users_table
from tests.conftest import WEB_HEADERS, as_bearer, bearer_token, error_of, sign_up

HOME = {
    "label": "Home",
    "line1": "12 MG Road",
    "line2": "Near City Mall",
    "city": "Jaipur",
    "state": "Rajasthan",
    "pincode": "302 001",
}


def add_address(client: TestClient, **changes: str) -> dict[str, object]:
    response = client.post("/api/users/addresses", json=HOME | changes, headers=WEB_HEADERS)
    assert response.status_code == 201, response.text
    address: dict[str, object] = response.json()
    return address


def test_user_updates_name_and_city(client: TestClient) -> None:
    sign_up(client)

    response = client.put(
        "/api/users/profile",
        json={"full_name": "  Ayesha  K. Khan ", "city": "Udaipur"},
        headers=WEB_HEADERS,
    )

    assert response.status_code == 200
    me = client.get("/api/auth/me").json()
    assert (me["full_name"], me["city"]) == ("Ayesha K. Khan", "Udaipur")


def test_rows_record_when_they_were_added_and_last_changed(client: TestClient) -> None:
    sign_up(client)
    added, first_saved = account_times(client)

    client.put(
        "/api/users/profile",
        json={"full_name": "Ayesha Khan", "city": "Udaipur"},
        headers=WEB_HEADERS,
    )

    created_at, updated_at = account_times(client)
    assert created_at == added
    assert updated_at > first_saved


def account_times(client: TestClient) -> tuple[datetime, datetime]:
    columns = select(users_table.c.created_at, users_table.c.updated_at)
    with client.app.state.database.transaction() as session:  # type: ignore[attr-defined]
        created_at, updated_at = session.execute(columns).one()
    return created_at, updated_at


def test_profile_update_explains_an_invalid_field(client: TestClient) -> None:
    sign_up(client)

    response = client.put(
        "/api/users/profile", json={"full_name": "A", "city": "Udaipur"}, headers=WEB_HEADERS
    )

    assert response.status_code == 422
    assert error_of(response)["field"] == "full_name"


def test_user_adds_and_lists_saved_addresses(client: TestClient) -> None:
    sign_up(client)

    added = add_address(client)
    add_address(client, label="Office", line2="")

    listed = client.get("/api/users/addresses").json()
    assert added["pincode"] == "302001"
    assert [address["label"] for address in listed] == ["Home", "Office"]


def test_address_with_an_invalid_pin_code_is_refused(client: TestClient) -> None:
    sign_up(client)

    response = client.post(
        "/api/users/addresses", json=HOME | {"pincode": "02001"}, headers=WEB_HEADERS
    )

    assert response.status_code == 422
    assert error_of(response)["field"] == "pincode"


def test_user_removes_a_saved_address(client: TestClient) -> None:
    sign_up(client)
    address = add_address(client)

    response = client.delete(f"/api/users/addresses/{address['id']}", headers=WEB_HEADERS)

    assert response.status_code == 204
    assert client.get("/api/users/addresses").json() == []


def test_another_users_address_cannot_be_seen_or_removed(client: TestClient) -> None:
    sign_up(client)
    address = add_address(client)
    sign_up(client, email="other@example.com", phone="9123456789")
    other = as_bearer(bearer_token(client, "other@example.com", "StrongPass1"))

    listed = client.get("/api/users/addresses", headers=other).json()
    removed = client.delete(f"/api/users/addresses/{address['id']}", headers=other)

    assert listed == []
    assert removed.status_code == 404
