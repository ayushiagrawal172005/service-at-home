"""Builds the web application."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend import health
from backend.core.config import Settings
from backend.core.database import Database
from backend.core.errors import (
    AuthenticationError,
    ConflictError,
    DomainError,
    InvalidInputError,
    NotFoundError,
    PermissionDeniedError,
    TooManyAttemptsError,
)
from backend.core.security import PasswordHasher, TokenService
from backend.modules.admin import router as admin
from backend.modules.auth import router as auth
from backend.modules.auth.dependencies import BrowserSession
from backend.modules.auth.rate_limiter import LoginRateLimiter
from backend.modules.availability import router as availability
from backend.modules.bookings import router as bookings
from backend.modules.categories import router as categories
from backend.modules.listings import router as listings
from backend.modules.pricing import router as pricing
from backend.modules.providers import router as providers
from backend.modules.users import router as users

ERROR_STATUS = {
    InvalidInputError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    AuthenticationError: status.HTTP_401_UNAUTHORIZED,
    PermissionDeniedError: status.HTTP_403_FORBIDDEN,
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    TooManyAttemptsError: status.HTTP_429_TOO_MANY_REQUESTS,
}


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(title="Service at Home API", version="0.1.0")
    app.state.database = Database(settings.database_url)
    app.state.hasher = PasswordHasher(settings.password_hash_rounds)
    app.state.tokens = TokenService(settings.secret_key)
    app.state.login_limiter = LoginRateLimiter()
    app.state.browser_session = BrowserSession(secure=settings.is_production)
    app.add_exception_handler(DomainError, respond_to_domain_error)
    app.add_exception_handler(RequestValidationError, respond_to_invalid_request)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(categories.router)
    app.include_router(availability.router)  # before providers: see its docstring
    app.include_router(providers.router)
    app.include_router(listings.router)
    app.include_router(pricing.router)
    app.include_router(bookings.router)
    app.include_router(admin.router)
    return app


def error_response(status_code: int, message: str, field: str | None) -> JSONResponse:
    """Every error has the same shape, so the CLI and the web app can show its message."""
    return JSONResponse({"error": {"message": message, "field": field}}, status_code=status_code)


async def respond_to_domain_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)
    return error_response(ERROR_STATUS[type(error)], error.message, error.field)


async def respond_to_invalid_request(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    first_problem = error.errors()[0]
    field = str(first_problem["loc"][-1])
    return error_response(
        status.HTTP_422_UNPROCESSABLE_CONTENT, f"{field}: {first_problem['msg']}", field
    )


app = create_app(Settings.from_environment())
