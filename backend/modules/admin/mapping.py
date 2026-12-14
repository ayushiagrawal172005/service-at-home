"""Maps the audit log to its table."""

from sqlalchemy import Column, Enum, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from backend.core.database import UtcDateTime, mapper_registry, timestamp_columns
from backend.modules.admin.domain import AuditAction, AuditEntry
from backend.modules.users.domain import User

audit_entries_table = Table(
    "audit_entries",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("admin_id", ForeignKey("users.id"), nullable=False),
    Column(
        "action",
        Enum(
            AuditAction,
            native_enum=False,
            length=30,
            values_callable=lambda members: [member.value for member in members],
        ),
        nullable=False,
    ),
    Column("target_type", String(20), nullable=False),
    Column("target_id", Integer, nullable=False),
    Column("details", String(400), nullable=False),
    Column("at", UtcDateTime, nullable=False, index=True),
    *timestamp_columns(),
)

mapper_registry.map_imperatively(
    AuditEntry, audit_entries_table, properties={"admin": relationship(User, lazy="joined")}
)
