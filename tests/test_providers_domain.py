from collections.abc import Callable
from datetime import date

import pytest

from backend.core.errors import ConflictError, InvalidInputError
from backend.modules.providers.domain import ProviderDetails, ProviderProfile, VerificationStatus
from backend.modules.users.domain import AccountDetails, User

DETAILS = {
    "display_name": "Ravi Electricals",
    "title": "Licensed electrician",
    "bio": "Wiring, fittings and repairs for homes and shops.",
    "years_experience": 8,
    "city": "Jaipur",
}
REASON = "ID proof was not readable."


def details(**changes: object) -> ProviderDetails:
    return ProviderDetails.create(**(DETAILS | changes))  # type: ignore[arg-type]


def new_profile() -> ProviderProfile:
    account = AccountDetails.create(
        full_name="Ravi Kumar", email="ravi@example.com", phone="9876543210", city="Jaipur"
    )
    return ProviderProfile(User(account, password_hash="hash"), details())


def verified_profile() -> ProviderProfile:
    profile = new_profile()
    profile.approve()
    return profile


def rejected_profile() -> ProviderProfile:
    profile = new_profile()
    profile.reject(REASON)
    return profile


def suspended_profile() -> ProviderProfile:
    profile = verified_profile()
    profile.suspend(REASON)
    return profile


def test_a_new_profile_waits_for_verification() -> None:
    profile = new_profile()

    assert profile.status == VerificationStatus.PENDING
    assert not profile.is_bookable


def test_approving_makes_the_provider_bookable() -> None:
    profile = verified_profile()

    assert profile.is_bookable
    assert profile.verified_on == date.today()


def test_rejecting_tells_the_provider_why() -> None:
    profile = rejected_profile()

    assert profile.status == VerificationStatus.REJECTED
    assert profile.verification_note == REASON


def test_rejecting_or_suspending_without_a_reason_is_refused() -> None:
    with pytest.raises(InvalidInputError) as refusal:
        new_profile().reject("  ")

    assert refusal.value.field == "note"


def test_a_rejected_profile_goes_back_for_review_when_updated() -> None:
    profile = rejected_profile()

    profile.update_details(details(bio="Wiring and repairs. ID proof attached again."))

    assert profile.status == VerificationStatus.PENDING
    assert profile.verification_note == ""


def test_a_suspended_provider_can_be_reinstated() -> None:
    profile = suspended_profile()
    assert not profile.is_bookable

    profile.approve("Documents renewed.")

    assert profile.is_bookable


@pytest.mark.parametrize(
    ("profile_in", "decide"),
    [
        (verified_profile, lambda profile: profile.approve()),
        (rejected_profile, lambda profile: profile.approve()),
        (verified_profile, lambda profile: profile.reject(REASON)),
        (suspended_profile, lambda profile: profile.reject(REASON)),
        (new_profile, lambda profile: profile.suspend(REASON)),
        (rejected_profile, lambda profile: profile.suspend(REASON)),
    ],
)
def test_changes_that_do_not_fit_the_current_status_are_refused(
    profile_in: Callable[[], ProviderProfile], decide: Callable[[ProviderProfile], None]
) -> None:
    profile = profile_in()
    status_before = profile.status

    with pytest.raises(ConflictError):
        decide(profile)
    assert profile.status == status_before


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"years_experience": 61}, "years_experience"),
        ({"years_experience": -1}, "years_experience"),
        ({"bio": "Too short"}, "bio"),
        ({"display_name": ""}, "display_name"),
    ],
)
def test_details_are_checked(changes: dict[str, object], field: str) -> None:
    with pytest.raises(InvalidInputError) as problem:
        details(**changes)

    assert problem.value.field == field
