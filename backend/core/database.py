"""Database connection, object mapping, migrations and transactions."""

from collections.abc import Iterator
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from typing import Annotated

from alembic import command
from alembic.config import Config
from fastapi import Depends, Request
from sqlalchemy import Column, DateTime, Dialect, TypeDecorator, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, registry, sessionmaker

from backend.core.config import PROJECT_ROOT

MIGRATIONS_FOLDER = PROJECT_ROOT / "migrations"

# Domain classes are mapped to tables here, so they stay free of database code.
mapper_registry = registry()


class UtcDateTime(TypeDecorator[datetime]):
    """A moment, saved in UTC. SQLite forgets time zones, so UTC is put back when read."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return None if value is None else value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


def _now() -> datetime:
    return datetime.now(UTC)


def timestamp_columns() -> tuple[Column[datetime], Column[datetime]]:
    """When a row was added and last changed, kept up to date on every save."""
    return (
        Column("created_at", UtcDateTime, nullable=False, default=_now),
        Column("updated_at", UtcDateTime, nullable=False, default=_now, onupdate=_now),
    )


class Database:
    """Owns the connection pool for one database."""

    def __init__(self, url: str) -> None:
        # SQLite connections are shared across the server's worker threads.
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self._engine = create_engine(url, connect_args=connect_args)
        self._sessions = sessionmaker(self._engine, expire_on_commit=False)

    def is_reachable(self) -> bool:
        try:
            with self._engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True

    def migrate(self) -> None:
        """Brings the tables up to date with the latest migration."""
        config = Config()
        config.set_main_option("script_location", MIGRATIONS_FOLDER.as_posix())
        with self._engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")

    def transaction(self) -> AbstractContextManager[Session]:
        """A session that commits when the block succeeds and rolls back when it fails."""
        return self._sessions.begin()

    def close(self) -> None:
        """Closes every pooled connection."""
        self._engine.dispose()


def get_database(request: Request) -> Database:
    """FastAPI dependency: the database the running app was created with."""
    database: Database = request.app.state.database
    return database


def open_transaction(request: Request) -> Iterator[Session]:
    with get_database(request).transaction() as session:
        yield session


# One transaction per request, committed before the response is sent.
DbSession = Annotated[Session, Depends(open_transaction, scope="function")]
