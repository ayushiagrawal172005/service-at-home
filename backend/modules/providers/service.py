"""Use cases for professionals managing their own provider profile, and for customers viewing it."""

from backend.core.errors import ConflictError, NotFoundError
from backend.modules.providers.domain import ProviderDetails, ProviderProfile
from backend.modules.providers.repository import NOT_FOUND, ProviderRepository
from backend.modules.users.domain import User


class ProviderService:
    def __init__(self, providers: ProviderRepository) -> None:
        self._providers = providers

    def create(self, user: User, details: ProviderDetails) -> ProviderProfile:
        if self._providers.find_by_user(user.id) is not None:
            raise ConflictError("You already have a provider profile.")
        provider = ProviderProfile(user, details)
        self._providers.save(provider)
        return provider

    def update(self, user: User, details: ProviderDetails) -> ProviderProfile:
        provider = self.own(user)
        provider.update_details(details)
        self._providers.save(provider)
        return provider

    def own(self, user: User) -> ProviderProfile:
        provider = self._providers.find_by_user(user.id)
        if provider is None:
            raise NotFoundError("You have not set up a provider profile yet.")
        return provider

    def public(self, provider_id: int) -> ProviderProfile:
        """Profiles that are not verified are "not found", so they stay private."""
        provider = self._providers.get(provider_id)
        if not provider.is_bookable:
            raise NotFoundError(NOT_FOUND)
        return provider
