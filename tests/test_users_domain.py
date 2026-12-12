import pytest

from backend.core.errors import ConflictError, InvalidInputError, NotFoundError
from backend.modules.users.domain import (
    AccountDetails,
    AddressDetails,
    Email,
    NewPassword,
    PhoneNumber,
    PinCode,
    Role,
    User,
    parse_login_id,
)


def new_user() -> User:
    details = AccountDetails.create(
        full_name="  Ayesha   Khan ", email="Ayesha@Example.com", phone="9876543210", city="Jaipur"
    )
    return User(details, password_hash="hash")


def test_email_is_stored_in_lowercase_without_spaces() -> None:
    assert Email("  Ayesha@Example.COM ").value == "ayesha@example.com"


@pytest.mark.parametrize("raw", ["", "ayesha", "ayesha@example", "a b@example.com"])
def test_invalid_email_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidInputError) as error:
        Email(raw)

    assert error.value.field == "email"


@pytest.mark.parametrize("raw", ["9876543210", "+91 98765 43210", "+91-98765-43210"])
def test_mobile_number_is_stored_as_ten_digits(raw: str) -> None:
    assert PhoneNumber(raw).value == "9876543210"


@pytest.mark.parametrize("raw", ["5876543210", "987654321", "98765432101", "98765abcde"])
def test_invalid_mobile_number_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidInputError):
        PhoneNumber(raw)


@pytest.mark.parametrize("raw", ["short1", "onlyletters", "12345678", "a1" * 40])
def test_weak_or_overlong_password_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidInputError):
        NewPassword(raw)


def test_login_id_can_be_an_email_or_a_mobile_number() -> None:
    assert isinstance(parse_login_id("ayesha@example.com"), Email)
    assert isinstance(parse_login_id("+91 9876543210"), PhoneNumber)


def test_unrecognised_login_id_points_at_the_identifier_field() -> None:
    with pytest.raises(InvalidInputError) as error:
        parse_login_id("not-a-login")

    assert error.value.field == "identifier"


def test_account_details_are_tidied() -> None:
    user = new_user()

    assert (user.full_name, user.email) == ("Ayesha Khan", "ayesha@example.com")


def test_new_user_is_a_customer_only() -> None:
    assert new_user().roles == [Role.CUSTOMER]


def test_admin_is_also_a_customer() -> None:
    user = new_user()
    user.grant_admin()

    assert user.roles == [Role.CUSTOMER, Role.ADMIN]


def home_address() -> AddressDetails:
    return AddressDetails.create(
        label="Home",
        line1="12 MG Road",
        line2="",
        city="Jaipur",
        state="Rajasthan",
        pincode="302001",
    )


@pytest.mark.parametrize("raw", ["012345", "30200", "3020011", "30200a"])
def test_invalid_pin_code_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidInputError) as error:
        PinCode(raw)

    assert error.value.field == "pincode"


def test_profile_update_tidies_name_and_city() -> None:
    user = new_user()

    user.update_profile(full_name=" Ayesha  Khan ", city=" Udaipur ")

    assert (user.full_name, user.city) == ("Ayesha Khan", "Udaipur")


def test_a_user_can_save_at_most_ten_addresses() -> None:
    user = new_user()
    for _ in range(User.MAX_ADDRESSES):
        user.add_address(home_address())

    with pytest.raises(InvalidInputError, match="up to 10"):
        user.add_address(home_address())


def test_removing_an_address_the_user_does_not_own_is_not_found() -> None:
    with pytest.raises(NotFoundError):
        new_user().remove_address(42)


def test_changing_the_password_ends_existing_sessions() -> None:
    user = new_user()
    old_version = user.session_version

    user.change_password("new-hash")

    assert not user.is_session_current(old_version)
    assert user.password_hash == "new-hash"


def test_suspending_ends_sessions_until_the_account_is_activated() -> None:
    user = new_user()

    user.suspend()
    suspended = (user.is_active, user.is_session_current(1))
    user.activate()

    assert suspended == (False, False)
    assert user.is_active


def test_an_account_is_suspended_or_activated_only_once() -> None:
    user = new_user()

    with pytest.raises(ConflictError):
        user.activate()
    user.suspend()
    with pytest.raises(ConflictError):
        user.suspend()
