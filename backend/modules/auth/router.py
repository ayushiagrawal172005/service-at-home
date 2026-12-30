"""Auth endpoints. The web app gets a session cookie; the CLI asks for a bearer token."""

from fastapi import APIRouter, Response, status

from backend.modules.auth.dependencies import AuthServiceDep, BrowserSessionDep, CurrentUser
from backend.modules.auth.schemas import (
    AccessToken,
    ChangePasswordRequest,
    LoginRequest,
    SignUpRequest,
)
from backend.modules.users.domain import AccountDetails, NewPassword, parse_login_id
from backend.modules.users.schemas import UserView

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    body: SignUpRequest, response: Response, auth: AuthServiceDep, browser: BrowserSessionDep
) -> UserView:
    """Open an account and log in to the web app."""
    details = AccountDetails.create(
        full_name=body.full_name, email=body.email, phone=body.phone, city=body.city
    )
    session = auth.register(details, NewPassword(body.password))
    browser.start(response, session.token)
    return UserView.of(session.user)


@router.post("/login")
def login(
    body: LoginRequest, response: Response, auth: AuthServiceDep, browser: BrowserSessionDep
) -> UserView:
    """Log in to the web app with an email address or mobile number."""
    session = auth.login(parse_login_id(body.identifier), body.password)
    browser.start(response, session.token)
    return UserView.of(session.user)


@router.post("/token")
def issue_token(body: LoginRequest, auth: AuthServiceDep) -> AccessToken:
    """Log in from the CLI or another program; send the token as a bearer header."""
    session = auth.login(parse_login_id(body.identifier), body.password)
    return AccessToken(access_token=session.token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    user: CurrentUser, response: Response, auth: AuthServiceDep, browser: BrowserSessionDep
) -> None:
    """Log out everywhere: every session of this account ends."""
    auth.logout(user)
    browser.end(response)


@router.get("/me")
def read_current_user(user: CurrentUser) -> UserView:
    return UserView.of(user)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    body: ChangePasswordRequest,
    user: CurrentUser,
    response: Response,
    auth: AuthServiceDep,
    browser: BrowserSessionDep,
) -> None:
    """Change the password; every other session ends."""
    new_password = NewPassword(body.new_password, field="new_password")
    session = auth.change_password(user, body.current_password, new_password)
    browser.start(response, session.token)
