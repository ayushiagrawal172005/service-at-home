from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from tests.conftest import as_bearer, bearer_token, error_of, sign_up
from tests.test_listings_api import approve, new_provider

PATH = "/api/providers/availability"
WEEKDAYS_9_TO_6 = [{"weekday": day, "starts": "09:00", "ends": "18:00"} for day in range(5)]
NEXT_WEEK = datetime.now(UTC) + timedelta(days=7)


def holiday(**changes: str) -> dict[str, str]:
    return {
        "starts_at": NEXT_WEEK.isoformat(),
        "ends_at": (NEXT_WEEK + timedelta(days=2)).isoformat(),
        "reason": "Family wedding",
    } | changes


def test_a_provider_sets_their_week_and_customers_see_it(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    headers, provider_id = new_provider(client, "Meera Home Care", "9822222222")
    empty = client.get(PATH, headers=headers).json()

    saved = client.put(
        PATH,
        json={"hours": WEEKDAYS_9_TO_6, "min_notice_hours": 4, "max_advance_days": 30},
        headers=headers,
    )
    client.post(f"{PATH}/blocks", json=holiday(), headers=headers)
    hidden_before_approval = client.get(f"/api/providers/{provider_id}/availability")
    approve(client, admin_headers, provider_id)
    client.cookies.clear()
    public = client.get(f"/api/providers/{provider_id}/availability").json()

    assert empty == {"hours": [], "min_notice_hours": 2, "max_advance_days": 90, "blocked": []}
    assert saved.status_code == 200
    assert saved.json()["hours"][0] == {"weekday": 0, "starts": "09:00:00", "ends": "18:00:00"}
    assert hidden_before_approval.status_code == 404
    assert len(public["hours"]) == 5
    assert public["min_notice_hours"] == 4
    assert "reason" not in public["blocked"][0]  # why a provider is away stays private


def test_saving_the_week_replaces_the_old_one(client: TestClient) -> None:
    headers, _ = new_provider(client, "Meera Home Care", "9822222222")
    client.put(PATH, json={"hours": WEEKDAYS_9_TO_6}, headers=headers)

    night_shift = [{"weekday": 5, "starts": "20:00", "ends": "08:00"}]
    saved = client.put(PATH, json={"hours": night_shift}, headers=headers).json()

    assert saved["hours"] == [{"weekday": 5, "starts": "20:00:00", "ends": "08:00:00"}]


def test_a_provider_blocks_and_unblocks_time(client: TestClient) -> None:
    headers, _ = new_provider(client, "Meera Home Care", "9822222222")

    created = client.post(f"{PATH}/blocks", json=holiday(), headers=headers)
    listed = client.get(PATH, headers=headers).json()["blocked"]
    removed = client.delete(f"{PATH}/blocks/{created.json()['id']}", headers=headers)

    assert created.status_code == 201
    assert listed[0]["reason"] == "Family wedding"
    assert removed.status_code == 204
    assert client.get(PATH, headers=headers).json()["blocked"] == []


def test_a_provider_cannot_remove_someone_elses_block(client: TestClient) -> None:
    meera, _ = new_provider(client, "Meera Home Care", "9822222222")
    block_id = client.post(f"{PATH}/blocks", json=holiday(), headers=meera).json()["id"]
    ravi, _ = new_provider(client, "Ravi Electricals", "9811111111")

    response = client.delete(f"{PATH}/blocks/{block_id}", headers=ravi)

    assert response.status_code == 404
    assert len(client.get(PATH, headers=meera).json()["blocked"]) == 1


def test_a_block_that_ends_before_it_starts_is_refused(client: TestClient) -> None:
    headers, _ = new_provider(client, "Meera Home Care", "9822222222")

    response = client.post(
        f"{PATH}/blocks",
        json=holiday(ends_at=(NEXT_WEEK - timedelta(hours=1)).isoformat()),
        headers=headers,
    )

    assert response.status_code == 422
    assert error_of(response)["field"] == "ends_at"


def test_only_providers_have_working_hours(client: TestClient) -> None:
    sign_up(client)
    client.cookies.clear()
    headers = as_bearer(bearer_token(client, "ayesha@example.com", "StrongPass1"))

    response = client.put(PATH, json={"hours": WEEKDAYS_9_TO_6}, headers=headers)

    assert response.status_code == 403
    assert client.put(PATH, json={"hours": []}).status_code == 401
