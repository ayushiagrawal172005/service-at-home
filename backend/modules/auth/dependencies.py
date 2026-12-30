"""Finds out who is calling, for any endpoint that needs a logged-in user."""

from typing import Annotated

from fastapi import Depends, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.core.database import DbSession
from backend.core.errors import AuthenticationError, PermissionDeniedError
from backend.core.security import SESSION_LIFETIME
from backend.modules.auth.service import AuthService
from backend.modules.users.domain import User
from backend.modules.users.repository import UserRepository

SESSION_COOKIE = "sah_session"
CSRF_HEADER = "X-CSRF-Protection"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

# The CLI sends its token as a bearer header; the web app relies on the session cookie.
bearer_scheme = HTTPBearer(auto_error=False)


class BrowserSession:
    """Keeps the web app's session token in a cookie that page scripts cannot read."""

    def __init__(self, secure: bool) -> None:
        self._secure = secure

    def start(self, response: Response, token: str) -> None:
        response.set_cookie(
            SESSION_COOKIE,
            token,
            max_age=int(SESSION_LIFETIME.total_seconds()),
            path="/api",
            secure=self._secure,
            httponly=True,
            samesite="lax",
        )

    def end(self, response: Response) -> None:
        response.delete_cookie(
            SESSION_COOKIE, path="/api", secure=self._secure, httponly=True, samesite="lax"
        )


def get_auth_service(request: Request, session: DbSession) -> AuthService:
    state = request.app.state
    return AuthService(
        UserRepository(session),
        hasher=state.hasher,
        tokens=state.tokens,
        login_limiter=state.login_limiter,
    )


def get_browser_session(request: Request) -> BrowserSession:
    browser_session: BrowserSession = request.app.state.browser_session
    return browser_session


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
BrowserSessionDep = Annotated[BrowserSession, Depends(get_browser_session)]


def get_current_user(
    request: Request,
    auth: AuthServiceDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    if credentials:
        return auth.authenticate(credentials.credentials)
    return auth.authenticate(_cookie_token(request))


def _cookie_token(request: Request) -> str:
    token = request.cookies.get(SESSION_COOKIE)
    if token is None:
        raise AuthenticationError("You are not logged in.")
    # Other websites cannot add custom headers to requests they trigger, so this
    # header proves the request came from our own web app (protection against CSRF).
    if request.method not in SAFE_METHODS and CSRF_HEADER not in request.headers:
        raise PermissionDeniedError("This request was blocked for your security.")
    return token


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_admin(user: CurrentUser) -> User:
    if not user.is_admin:
        raise PermissionDeniedError("Only administrators can do this.")
    return user


CurrentAdmin = Annotated[User, Depends(get_current_admin)]
