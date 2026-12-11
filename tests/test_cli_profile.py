"""Profile and address commands, run against the real API on a temporary database."""

import pytest

from tests.conftest import SIGN_UP_ANSWERS, RunCli

HOME_OPTIONS = [
    "--label", "Home", "--line1", "12 MG Road", "--line2", "", "--city", "Jaipur",
    "--state", "Rajasthan", "--pincode", "302001",
]  # fmt: skip


@pytest.fixture
def signed_up(sah: RunCli) -> RunCli:
    sah("signup", answers=SIGN_UP_ANSWERS)
    return sah


def test_profile_show_lists_the_account_details(signed_up: RunCli) -> None:
    result = signed_up("profile", "show")

    assert "Ayesha Khan" in result.output


def test_profile_update_asks_only_for_what_is_missing(signed_up: RunCli) -> None:
    result = signed_up("profile", "update", "--city", "Udaipur", answers="Ayesha K. Khan\n")

    assert "Profile updated" in result.output
    details = signed_up("profile", "show").output
    assert "Ayesha K. Khan" in details
    assert "Udaipur" in details


def test_address_add_then_list(signed_up: RunCli) -> None:
    added = signed_up("address", "add", *HOME_OPTIONS)

    listed = signed_up("address", "list")

    assert "Address saved: Home" in added.output
    assert "12 MG Road, Jaipur, Rajasthan 302001" in listed.output


def test_address_add_asks_for_each_detail(signed_up: RunCli) -> None:
    answers = "Office\n5 Tonk Road\n\nJaipur\nRajasthan\n302015\n"

    result = signed_up("address", "add", answers=answers)

    assert "Address saved: Office" in result.output


def test_address_list_explains_how_to_add_the_first_one(signed_up: RunCli) -> None:
    result = signed_up("address", "list")

    assert "sah address add" in result.output


def test_address_remove(signed_up: RunCli) -> None:
    signed_up("address", "add", *HOME_OPTIONS)

    result = signed_up("address", "remove", "1")

    assert "Address removed" in result.output
    assert "no saved addresses" in signed_up("address", "list").output
