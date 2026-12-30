from typing import Any

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from backend import manage
from backend.core.config import Settings
from tests.conftest import error_of, sign_up

ADMIN_CATEGORIES = "/api/admin/categories"


def create(client: TestClient, headers: dict[str, str], **body: Any) -> dict[str, Any]:
    response = client.post(ADMIN_CATEGORIES, json=body, headers=headers)
    assert response.status_code == 201, response.text
    category: dict[str, Any] = response.json()
    return category


def update(
    client: TestClient, headers: dict[str, str], category: dict[str, Any], **changes: Any
) -> Any:
    fields = ["name", "description", "sort_order", "is_active", "commission_bps"]
    body = {field: category[field] for field in fields} | changes
    return client.put(f"{ADMIN_CATEGORIES}/{category['id']}", json=body, headers=headers)


@pytest.fixture
def home_repair(client: TestClient, admin_headers: dict[str, str]) -> dict[str, Any]:
    category = create(client, admin_headers, name="Home Maintenance & Repair")
    create(client, admin_headers, name="Electricians", parent_id=category["id"])
    create(client, admin_headers, name="Plumbers", parent_id=category["id"])
    return category


def test_admin_adds_a_category_and_its_subcategories(
    client: TestClient, home_repair: dict[str, Any]
) -> None:
    catalogue = client.get("/api/categories").json()

    assert catalogue[0]["slug"] == "home-maintenance-repair"
    assert [sub["name"] for sub in catalogue[0]["subcategories"]] == ["Electricians", "Plumbers"]


def test_category_names_must_be_unique(
    client: TestClient, admin_headers: dict[str, str], home_repair: dict[str, Any]
) -> None:
    response = client.post(ADMIN_CATEGORIES, json={"name": "electricians"}, headers=admin_headers)

    assert response.status_code == 409
    assert error_of(response)["field"] == "name"


def test_subcategories_cannot_be_nested_deeper(
    client: TestClient, admin_headers: dict[str, str], home_repair: dict[str, Any]
) -> None:
    electricians_id = client.get("/api/categories").json()[0]["subcategories"][0]["id"]

    response = client.post(
        ADMIN_CATEGORIES,
        json={"name": "Wiring", "parent_id": electricians_id},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_customers_cannot_change_the_catalogue(client: TestClient) -> None:
    assert client.post(ADMIN_CATEGORIES, json={"name": "Spa"}).status_code == 401
    sign_up(client)

    response = client.post(
        ADMIN_CATEGORIES, json={"name": "Spa"}, headers={"X-CSRF-Protection": "1"}
    )

    assert response.status_code == 403


def test_disabled_categories_are_hidden_from_customers_but_not_admins(
    client: TestClient, admin_headers: dict[str, str], home_repair: dict[str, Any]
) -> None:
    response = update(client, admin_headers, home_repair, is_active=False)

    assert response.status_code == 200
    assert client.get("/api/categories").json() == []
    assert client.get("/api/categories/electricians").status_code == 404
    admin_view = client.get(ADMIN_CATEGORIES, headers=admin_headers).json()
    assert admin_view[0]["is_active"] is False


def test_admin_renames_reorders_and_sets_commission(
    client: TestClient, admin_headers: dict[str, str], home_repair: dict[str, Any]
) -> None:
    create(client, admin_headers, name="Fitness & Wellness")

    response = update(
        client, admin_headers, home_repair, name="Home Repairs", sort_order=9, commission_bps=1200
    )

    assert response.json()["slug"] == "home-repairs"
    assert response.json()["commission_bps"] == 1200
    names = [category["name"] for category in client.get("/api/categories").json()]
    assert names == ["Fitness & Wellness", "Home Repairs"]


def test_commission_above_fifty_percent_is_refused(
    client: TestClient, admin_headers: dict[str, str], home_repair: dict[str, Any]
) -> None:
    response = update(client, admin_headers, home_repair, commission_bps=6000)

    assert response.status_code == 422
    assert error_of(response)["field"] == "commission_bps"


def test_category_page_shows_one_category(client: TestClient, home_repair: dict[str, Any]) -> None:
    category = client.get("/api/categories/home-maintenance-repair").json()

    assert len(category["subcategories"]) == 2
    assert client.get("/api/categories/no-such-category").status_code == 404


def test_seed_command_loads_the_catalogue_only_once(
    client: TestClient, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", settings.database_url)

    first = CliRunner().invoke(manage.app, ["seed-categories"])
    second = CliRunner().invoke(manage.app, ["seed-categories"])

    assert "loaded" in first.output
    assert "nothing was loaded" in second.output
    assert len(client.get("/api/categories").json()) == 8
