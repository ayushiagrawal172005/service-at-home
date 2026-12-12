"""Working hours commands, run against the real API on a temporary database."""

import pytest
from fastapi.testclient import TestClient

from cli.api_client import ApiError
from tests.conftest import SIGN_UP_ANSWERS, RunCli
from tests.test_cli_listings import PROVIDER_ANSWERS, approve

# Monday to Sunday, then notice in hours and days ahead (Enter keeps the default).
# Wednesday's first answer is not a time, so it is asked again.
WEEK_ANSWERS = "09:00-18:00\n9:00-13:00, 16:00-20:00\nsometimes\noff\n\n20:00-08:00\noff\n\n4\n\n"


@pytest.fixture
def provider(sah: RunCli) -> RunCli:
    sah("signup", answers=SIGN_UP_ANSWERS)
    sah("provider", "setup", answers=PROVIDER_ANSWERS)
    return sah


def test_a_provider_sets_their_week(provider: RunCli) -> None:
    before = provider("provider", "hours", "show").output

    result = provider("provider", "hours", "set", answers=WEEK_ANSWERS)

    assert "Customers cannot book you until you set hours" in before
    assert "Write hours like 09:00-18:00" in result.output
    assert "Working hours saved" in result.output
    assert "09:00-13:00, 16:00-20:00" in result.output
    assert "20:00-08:00" in result.output
    assert "Book at least 4 hours ahead, up to 90 days ahead." in result.output


def test_a_provider_blocks_and_unblocks_a_holiday(provider: RunCli) -> None:
    blocked = provider(
        "provider", "block", "--from", "2030-01-01 00:00", "--to", "2030-01-03 00:00",
        "--reason", "Family wedding",
    )  # fmt: skip
    shown = provider("provider", "hours", "show").output

    unblocked = provider("provider", "unblock", "1")

    assert "Undo with: sah provider unblock 1" in blocked.output
    assert "Family wedding" in shown
    assert "Blocked period removed" in unblocked.output
    assert "Family wedding" not in provider("provider", "hours", "show").output


def test_customers_see_a_verified_providers_week(
    provider: RunCli, client: TestClient, admin_headers: dict[str, str]
) -> None:
    provider("provider", "hours", "set", answers=WEEK_ANSWERS)
    provider("provider", "block", "--from", "2030-01-01 00:00", "--to", "2030-01-03 00:00")
    hidden = provider("availability", "1")

    approve(client, admin_headers)
    shown = provider("availability", "1").output

    assert isinstance(hidden.exception, ApiError)
    assert "Monday" in shown
    assert "Away from" in shown
    assert "Reason" not in shown
