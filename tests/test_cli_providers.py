"""Provider and verification commands, run against the real API on a temporary database."""

from cli.api_client import ApiError
from cli.session_store import SessionStore
from tests.conftest import SIGN_UP_ANSWERS, RunCli

SETUP_ANSWERS = "Ravi Electricals\nLicensed electrician\n8\nJaipur\nWiring and repairs for homes.\n"
REASON = "Please add your licence number."


def become_provider(sah: RunCli) -> None:
    sah("signup", answers=SIGN_UP_ANSWERS)
    sah("provider", "setup", answers=SETUP_ANSWERS)


def as_admin(store: SessionStore, admin_headers: dict[str, str]) -> str:
    """Switches the CLI to the admin account; returns the token it replaced."""
    previous = store.token
    assert previous is not None
    store.save_token(admin_headers["Authorization"].removeprefix("Bearer "))
    return previous


def test_a_new_provider_waits_for_verification(sah: RunCli) -> None:
    sah("signup", answers=SIGN_UP_ANSWERS)

    setup = sah("provider", "setup", answers=SETUP_ANSWERS)
    own = sah("provider", "me").output

    assert "Provider profile created" in setup.output
    assert "Ravi Electricals" in own
    assert "Waiting for verification" in own


def test_an_admin_approves_a_provider_who_then_has_a_public_profile(
    sah: RunCli, store: SessionStore, admin_headers: dict[str, str]
) -> None:
    become_provider(sah)
    as_admin(store, admin_headers)

    queue = sah("admin", "providers").output
    approved = sah("admin", "verify", "1", "--approve").output

    assert "Ravi Electricals" in queue
    assert "9876543210" in queue
    assert "Ravi Electricals is now verified" in approved
    assert "Verified since" in sah("provider", "view", "1").output
    assert "No pending providers." in sah("admin", "providers").output


def test_a_rejected_provider_sees_why_and_resubmits(
    sah: RunCli, store: SessionStore, admin_headers: dict[str, str]
) -> None:
    become_provider(sah)
    provider_token = as_admin(store, admin_headers)
    sah("admin", "verify", "1", "--reject", "--note", REASON)
    store.save_token(provider_token)

    rejected = sah("provider", "me").output
    updated = sah("provider", "update", "--bio", "Licence RJ-1234. Wiring and repairs.").output

    assert "Not approved" in rejected
    assert REASON in rejected
    assert "Sent to our team for review again" in updated


def test_verify_needs_exactly_one_decision(sah: RunCli) -> None:
    result = sah("admin", "verify", "1", "--approve", "--reject")

    assert isinstance(result.exception, ApiError)
    assert "Choose one of" in str(result.exception)
