"""The only place that queries saved accounts."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.users.domain import Email, LoginId, User
from backend.modules.users.mapping import users_table


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, user: User) -> None:
        self._session.add(user)
        self._session.flush()  # assigns ids to the user and any new addresses

    def find_by_id(self, user_id: int) -> User | None:
        return self._session.get(User, user_id)

    def find_by_login(self, login_id: LoginId) -> User | None:
        column = users_table.c.email if isinstance(login_id, Email) else users_table.c.phone
        return self._session.scalars(select(User).where(column == login_id.value)).one_or_none()
