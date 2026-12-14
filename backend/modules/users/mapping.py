"""Maps the User and Address classes to their tables."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from backend.core.database import mapper_registry, timestamp_columns
from backend.modules.users.domain import Address, User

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
    Column("is_active", Boolean, nullable=False),
    Column("session_version", Integer, nullable=False),
    *timestamp_columns(),
)

addresses_table = Table(
    "addresses",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("label", String(30), nullable=False),
    Column("line1", String(100), nullable=False),
    Column("line2", String(100), nullable=False),
    Column("city", String(60), nullable=False),
    Column("state", String(50), nullable=False),
    Column("pincode", String(6), nullable=False),
    *timestamp_columns(),
)

mapper_registry.map_imperatively(Address, addresses_table)
mapper_registry.map_imperatively(
    User,
    users_table,
    properties={
        "addresses": relationship(
            Address, cascade="all, delete-orphan", order_by=addresses_table.c.id
        )
    },
)
