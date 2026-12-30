"""Writes and reads the audit log. Every module that lets an admin change something uses it."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.admin.domain import AuditAction, AuditEntry
from backend.modules.admin.mapping import audit_entries_table
from backend.modules.users.domain import User


class AuditLog:
    RECENT = 100

    def __init__(self, session: Session) -> None:
        self._session = session

    def record(self, admin: User, action: AuditAction, target_id: int, details: str) -> None:
        """`details` says what was changed, such as a provider's name and the admin's note."""
        self._session.add(AuditEntry(admin, action, target_id, details[:400], datetime.now(UTC)))

    def recent(self) -> list[AuditEntry]:
        """Newest first."""
        query = select(AuditEntry).order_by(audit_entries_table.c.id.desc()).limit(self.RECENT)
        return list(self._session.scalars(query))


def with_note(subject: str, note: str) -> str:
    """ "Ravi Electricals — documents checked", or just the subject when there is no note."""
    note = " ".join(note.split())
    return f"{subject} — {note}" if note else subject
