"""Errors raised by business rules; every client shows their message to the user."""


class DomainError(Exception):
    def __init__(self, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.field = field


class InvalidInputError(DomainError):
    """A value the user entered breaks a rule."""


class AuthenticationError(DomainError):
    """The caller is not logged in, or their credentials are wrong."""


class NotFoundError(DomainError):
    """The thing asked for does not exist, or belongs to someone else."""


class PermissionDeniedError(DomainError):
    """The caller is logged in but may not do this."""


class ConflictError(DomainError):
    """The request clashes with data that already exists."""


class TooManyAttemptsError(DomainError):
    """The caller must wait before trying again."""
