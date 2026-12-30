"""Category commands, run against the real API on a temporary database."""

import json

import pytest

from cli.api_client import ApiError
from cli.session_store import SessionStore
from tests.conftest import SIGN_UP_ANSWERS, RunCli


@pytest.fixture
def as_admin(sah: RunCli, store: SessionStore, admin_headers: dict[str, str]) -> RunCli:
    store.save_token(admin_headers["Authorization"].removeprefix("Bearer "))
    return sah


def test_categories_explains_an_empty_catalogue(sah: RunCli) -> None:
    assert "no service categories yet" in sah("categories").output


def test_admin_builds_the_catalogue_that_everyone_browses(as_admin: RunCli) -> None:
    as_admin("admin", "category", "add", "--name", "Home Maintenance & Repair")
    added = as_admin("admin", "category", "add", "--name", "Electricians", "--parent", "1")

    tree = as_admin("categories").output

    assert "Category added: Electricians (ID 2)" in added.output
    assert "Home Maintenance & Repair #1" in tree
    assert "Electricians #2" in tree


def test_categories_print_json_for_scripts(as_admin: RunCli) -> None:
    empty = json.loads(as_admin("categories", "--json").output)
    as_admin("admin", "category", "add", "--name", "Spa")

    catalogue = json.loads(as_admin("categories", "--json").output)

    assert empty == []
    assert catalogue[0]["name"] == "Spa"
    assert catalogue[0]["subcategories"] == []


def test_admin_edits_only_what_is_given(as_admin: RunCli) -> None:
    as_admin("admin", "category", "add", "--name", "Spa", "--description", "Relax at home")

    as_admin("admin", "category", "edit", "1", "--commission", "12.5")

    listing = as_admin("admin", "category", "list").output
    assert "12.5%" in listing
    assert "Spa" in listing


def test_disable_and_enable_a_category(as_admin: RunCli) -> None:
    as_admin("admin", "category", "add", "--name", "Spa")

    as_admin("admin", "category", "disable", "1")
    hidden = as_admin("categories").output
    as_admin("admin", "category", "enable", "1")

    assert "no service categories yet" in hidden
    assert "Spa" in as_admin("categories").output


def test_customers_are_told_admin_commands_are_not_for_them(sah: RunCli) -> None:
    sah("signup", answers=SIGN_UP_ANSWERS)

    result = sah("admin", "category", "add", "--name", "Spa")

    assert isinstance(result.exception, ApiError)
    assert "Only administrators" in str(result.exception)
