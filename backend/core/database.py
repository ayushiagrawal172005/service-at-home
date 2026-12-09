"""Database connection."""

from fastapi import Request
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError


class Database:
    """Owns the connection pool for one database."""

    def __init__(self, url: str) -> None:
        # SQLite connections are shared across the server's worker threads.
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self._engine = create_engine(url, connect_args=connect_args)

    def is_reachable(self) -> bool:
        try:
            with self._engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True


def get_database(request: Request) -> Database:
    """FastAPI dependency: the database the running app was created with."""
    database: Database = request.app.state.database
    return database
