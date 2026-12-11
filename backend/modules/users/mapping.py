"""Maps the User class to the users table."""

from sqlalchemy import Boolean, Column, Integer, String, Table

from backend.core.database import mapper_registry
from backend.modules.users.domain import User

users_table = Table(
    "users",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("full_name", String(100), nullable=False),
    Column("email", String(254), nullable=False, unique=True),
    Column("phone", String(10), nullable=False, unique=True),
    Column("city", String(60), nullable=False),
    Column("password_hash", String(60), nullable=False),
    Column("is_admin", Boolean, nullable=False),
    Column("session_version", Integer, nullable=False),
)

mapper_registry.map_imperatively(User, users_table)
