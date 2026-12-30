"""The only place that queries saved provider profiles."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.errors import NotFoundError
from backend.modules.providers.domain import ProviderProfile, VerificationStatus
from backend.modules.providers.mapping import provider_profiles_table

NOT_FOUND = "This provider was not found."


class ProviderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, provider: ProviderProfile) -> None:
        self._session.add(provider)
        self._session.flush()  # assigns the id

    def get(self, provider_id: int) -> ProviderProfile:
        provider = self._session.get(ProviderProfile, provider_id)
        if provider is None:
            raise NotFoundError(NOT_FOUND)
        return provider

    def find_by_user(self, user_id: int) -> ProviderProfile | None:
        query = select(ProviderProfile).where(provider_profiles_table.c.user_id == user_id)
        return self._session.scalars(query).one_or_none()

    def with_status(self, status: VerificationStatus | None) -> list[ProviderProfile]:
        """Oldest first, so the review queue is handled in order; None means every status."""
        query = select(ProviderProfile).order_by(provider_profiles_table.c.id)
        if status is not None:
            query = query.where(provider_profiles_table.c.status == status)
        return list(self._session.scalars(query))
