"""Use cases for providers managing their listings and customers finding and pricing them."""

from datetime import datetime

from backend.core.errors import NotFoundError, PermissionDeniedError
from backend.modules.categories.repository import CategoryRepository
from backend.modules.listings.domain import Listing, ListingDetails, SearchCriteria
from backend.modules.listings.repository import NOT_FOUND, ListingRepository
from backend.modules.pricing.quote import PriceQuote
from backend.modules.providers.domain import ProviderProfile
from backend.modules.providers.repository import ProviderRepository
from backend.modules.users.domain import User


class ListingService:
    def __init__(
        self,
        listings: ListingRepository,
        providers: ProviderRepository,
        categories: CategoryRepository,
    ) -> None:
        self._listings = listings
        self._providers = providers
        self._categories = categories

    def create(self, user: User, category_id: int, details: ListingDetails) -> Listing:
        """Providers may prepare listings while they wait for verification."""
        listing = Listing(self._provider_of(user), self._categories.get(category_id), details)
        self._listings.save(listing)
        return listing

    def update(
        self,
        user: User,
        listing_id: int,
        category_id: int,
        details: ListingDetails,
        is_active: bool,
    ) -> Listing:
        listing = self._own_listing(user, listing_id)
        listing.update(self._categories.get(category_id), details)
        if is_active:
            listing.activate()
        else:
            listing.deactivate()
        self._listings.save(listing)
        return listing

    def deactivate(self, user: User, listing_id: int) -> None:
        listing = self._own_listing(user, listing_id)
        listing.deactivate()
        self._listings.save(listing)

    def mine(self, user: User) -> list[Listing]:
        return self._listings.of_provider(self._provider_of(user).id)

    def visible(self, listing_id: int) -> Listing:
        listing = self._listings.get(listing_id)
        if not listing.is_visible:
            raise NotFoundError(NOT_FOUND)
        return listing

    def search(self, criteria: SearchCriteria) -> tuple[list[Listing], int]:
        return self._listings.search(criteria)

    def quote(self, listing_id: int, starts_at: datetime, units: int) -> PriceQuote:
        return self.visible(listing_id).quote(starts_at, units)

    def _provider_of(self, user: User) -> ProviderProfile:
        provider = self._providers.find_by_user(user.id)
        if provider is None:
            raise PermissionDeniedError("Set up your provider profile first.")
        return provider

    def _own_listing(self, user: User, listing_id: int) -> Listing:
        # Someone else's listing is "not found", like a missing one.
        listing = self._listings.get(listing_id)
        if not listing.is_owned_by(user):
            raise NotFoundError(NOT_FOUND)
        return listing
