from typing import Any

import httpx
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from backend import manage
from backend.core.config import Settings
from tests.conftest import NEW_ACCOUNT

WEB_HEADERS = {"X-CSRF-Protection": "1"}


def sign_up(client: TestClient, **changes: str) -> httpx.Response:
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


def test_sign_up_opens_an_account_and_logs_in_to_the_web_app(client: TestClient) -> None:
    response = sign_up(client, email="Ayesha@Example.com", phone="+91 98765 43210")

    assert response.status_code == 201
    assert response.json() | {"id": 0} == {
        "id": 0,
        "full_name": "Ayesha Khan",
        "email": "ayesha@example.com",
        "phone": "9876543210",
        "city": "Jaipur",
        "roles": ["customer"],
    }
    assert client.get("/api/auth/me").json()["email"] == "ayesha@example.com"


def test_session_cookie_is_hidden_from_page_scripts(client: TestClient) -> None:
    cookie = sign_up(client).headers["set-cookie"]

    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie


def test_sign_up_rejects_an_email_already_registered(client: TestClient) -> None:
    sign_up(client)

    response = sign_up(client, phone="9123456789")

    assert response.status_code == 409
    assert error_of(response)["field"] == "email"


def test_sign_up_rejects_a_mobile_number_already_registered(client: TestClient) -> None:
    sign_up(client)

    response = sign_up(client, email="other@example.com", phone="+919876543210")

    assert response.status_code == 409
    assert error_of(response)["field"] == "phone"


def test_sign_up_explains_which_field_is_invalid(client: TestClient) -> None:
    response = sign_up(client, password="weak")

    assert response.status_code == 422
    assert error_of(response)["field"] == "password"


def test_missing_fields_are_reported_in_the_same_error_shape(client: TestClient) -> None:
    response = client.post("/api/auth/register", json={"email": "ayesha@example.com"})

    assert response.status_code == 422
    assert error_of(response)["field"] == "full_name"


def test_user_can_log_in_with_email_or_mobile_number(client: TestClient) -> None:
    sign_up(client)

    for identifier in ("AYESHA@example.com", "+91 98765 43210"):
        credentials = {"identifier": identifier, "password": "StrongPass1"}
        response = client.post("/api/auth/login", json=credentials)
        assert response.status_code == 200
        assert response.json()["full_name"] == "Ayesha Khan"


def test_wrong_password_and_unknown_account_get_the_same_answer(client: TestClient) -> None:
    sign_up(client)

    wrong_password = client.post(
        "/api/auth/token", json={"identifier": "ayesha@example.com", "password": "WrongPass1"}
    )
    unknown_account = client.post(
        "/api/auth/token", json={"identifier": "nobody@example.com", "password": "WrongPass1"}
    )

    assert wrong_password.status_code == unknown_account.status_code == 401
    assert error_of(wrong_password)["message"] == error_of(unknown_account)["message"]


def test_repeated_wrong_passwords_block_further_logins(client: TestClient) -> None:
    sign_up(client)
    for _ in range(5):
        client.post(
            "/api/auth/token", json={"identifier": "ayesha@example.com", "password": "Wrong1234"}
        )

    response = client.post(
        "/api/auth/token", json={"identifier": "ayesha@example.com", "password": "StrongPass1"}
    )

    assert response.status_code == 429


def test_bearer_token_identifies_the_cli_user(client: TestClient) -> None:
    sign_up(client)
    token = bearer_token(client, "9876543210", "StrongPass1")
    client.cookies.clear()

    response = client.get("/api/auth/me", headers=as_bearer(token))

    assert response.json()["phone"] == "9876543210"


def test_requests_without_a_session_are_refused(client: TestClient) -> None:
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_cookie_requests_that_change_data_need_the_csrf_header(client: TestClient) -> None:
    sign_up(client)

    response = client.post("/api/auth/logout")

    assert response.status_code == 403


def test_logout_ends_every_session_of_the_account(client: TestClient) -> None:
    sign_up(client)
    cli_token = bearer_token(client, "ayesha@example.com", "StrongPass1")

    assert client.post("/api/auth/logout", headers=WEB_HEADERS).status_code == 204

    assert client.get("/api/auth/me", headers=as_bearer(cli_token)).status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_changing_password_keeps_this_session_and_ends_the_others(client: TestClient) -> None:
    sign_up(client)
    other_session = bearer_token(client, "ayesha@example.com", "StrongPass1")

    response = client.post(
        "/api/auth/change-password",
        json={"current_password": "StrongPass1", "new_password": "NewStrongPass2"},
        headers=WEB_HEADERS,
    )

    assert response.status_code == 204
    assert client.get("/api/auth/me").status_code == 200
    assert client.get("/api/auth/me", headers=as_bearer(other_session)).status_code == 401
    assert bearer_token(client, "ayesha@example.com", "NewStrongPass2")


def test_changing_password_needs_the_current_password(client: TestClient) -> None:
    sign_up(client)

    response = client.post(
        "/api/auth/change-password",
        json={"current_password": "WrongPass1", "new_password": "NewStrongPass2"},
        headers=WEB_HEADERS,
    )

    assert response.status_code == 422
    assert error_of(response)["field"] == "current_password"


def test_server_command_creates_an_admin(
    client: TestClient, settings: Settings, monkeypatch: Any
) -> None:
    monkeypatch.setenv("DATABASE_URL", settings.database_url)
    options = [
        "--full-name",
        "Site Admin",
        "--email",
        "admin@example.com",
        "--phone",
        "9000000001",
        "--city",
        "Jaipur",
        "--password",
        "AdminPass1",
    ]

    result = CliRunner().invoke(manage.app, ["create-admin", *options])

    assert result.exit_code == 0, result.output
    token = bearer_token(client, "admin@example.com", "AdminPass1")
    me = client.get("/api/auth/me", headers=as_bearer(token)).json()
    assert me["roles"] == ["customer", "admin"]
