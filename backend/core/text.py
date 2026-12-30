"""Tidying and checking text that people type."""

from backend.core.errors import InvalidInputError


def clean_text(raw: str, field: str, max_length: int, min_length: int = 2) -> str:
    """Collapses runs of spaces and checks the length."""
    text = " ".join(raw.split())
    if not min_length <= len(text) <= max_length:
        raise InvalidInputError(
            f"Enter between {min_length} and {max_length} characters.", field=field
        )
    return text


def escape_like(text: str) -> str:
    """For a LIKE pattern: searching for "50%" should find "50%", not treat % as a wildcard."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
