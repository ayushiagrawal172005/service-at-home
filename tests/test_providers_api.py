from typing import Any

from fastapi.testclient import TestClient

from tests.conftest import WEB_HEADERS, error_of, sign_up

PROVIDER_DETAILS = {
    "display_name": "Ravi Electricals",
    "title": "Licensed electrician",
    "bio": "Wiring, fittings and repairs for homes and shops.",
    "years_experience": 8,
    "city": "Jaipur",
}
PUBLIC_FIELDS = {"id", "display_name", "title", "bio", "years_experience", "city", "verified_on"}


def become_provider(client: TestClient) -> dict[str, Any]:
    """Signs up a new account and sets up its provider profile, logged in by cookie."""
    sign_up(client)
    response = client.post("/api/providers/profile", json=PROVIDER_DETAILS, headers=WEB_HEADERS)
    assert response.status_code == 201
    provider: dict[str, Any] = response.json()
    return provider


def decide(
    client: TestClient, admin: dict[str, str], provider_id: int, decision: str, note: str = ""
) -> Any:
    return client.put(
        f"/api/admin/providers/{provider_id}/verify",
        json={"decision": decision, "note": note},
        headers=admin,
    )


def test_a_new_provider_waits_for_verification(client: TestClient) -> None:
    provider = become_provider(client)

    own = client.get("/api/providers/me").json()

    assert provider["status"] == "pending"
    assert own["display_name"] == "Ravi Electricals"
    assert own["status"] == "pending"


def test_one_account_has_one_provider_profile(client: TestClient) -> None:
    become_provider(client)

    second = client.post("/api/providers/profile", json=PROVIDER_DETAILS, headers=WEB_HEADERS)

    assert second.status_code == 409


def test_customers_are_told_they_have_no_provider_profile(client: TestClient) -> None:
    sign_up(client)

    response = client.get("/api/providers/me")

    assert response.status_code == 404
    assert "not set up a provider profile" in error_of(response)["message"]


def test_a_profile_becomes_public_only_once_approved(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    provider = become_provider(client)
    public_path = f"/api/providers/{provider['id']}"
    before = client.get(public_path)

    assert decide(client, admin_headers, provider["id"], "approve").status_code == 200
    after = client.get(public_path)

    assert before.status_code == 404
    assert after.status_code == 200
    assert set(after.json()) == PUBLIC_FIELDS  # no note, email or mobile number


def test_admins_review_the_pending_queue_with_contact_details(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    become_provider(client)

    pending = client.get("/api/admin/providers?status=pending", headers=admin_headers).json()
    verified = client.get("/api/admin/providers?status=verified", headers=admin_headers).json()

    assert [provider["display_name"] for provider in pending] == ["Ravi Electricals"]
    assert pending[0]["user"]["phone"] == "9876543210"
    assert verified == []


def test_a_rejected_provider_sees_why_and_can_resubmit(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    provider = become_provider(client)
    decide(client, admin_headers, provider["id"], "reject", "Please add your licence number.")
    rejected = client.get("/api/providers/me").json()

    updated = client.put(
        "/api/providers/profile",
        json=PROVIDER_DETAILS | {"bio": "Licence no. RJ-1234. Wiring, fittings and repairs."},
        headers=WEB_HEADERS,
    ).json()

    assert rejected["status"] == "rejected"
    assert rejected["verification_note"] == "Please add your licence number."
    assert updated["status"] == "pending"


def test_rejecting_needs_a_reason(client: TestClient, admin_headers: dict[str, str]) -> None:
    provider = become_provider(client)

    response = decide(client, admin_headers, provider["id"], "reject")

    assert response.status_code == 422
    assert error_of(response)["field"] == "note"


def test_suspending_hides_the_public_profile(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    provider = become_provider(client)
    decide(client, admin_headers, provider["id"], "approve")

    suspended = decide(client, admin_headers, provider["id"], "suspend", "Customer complaints.")

    assert suspended.json()["status"] == "suspended"
    assert client.get(f"/api/providers/{provider['id']}").status_code == 404


def test_a_decision_that_does_not_fit_the_status_is_refused(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    provider = become_provider(client)

    response = decide(client, admin_headers, provider["id"], "suspend", "Customer complaints.")

    assert response.status_code == 409
    assert error_of(response)["message"] == "Only verified providers can be suspended."


def test_only_admins_can_verify(client: TestClient) -> None:
    provider = become_provider(client)

    response = client.put(
        f"/api/admin/providers/{provider['id']}/verify",
        json={"decision": "approve"},
        headers=WEB_HEADERS,
    )

    assert response.status_code == 403
