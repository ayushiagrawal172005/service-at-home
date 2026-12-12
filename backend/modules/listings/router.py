"""Service listing endpoints: providers manage their listings; anyone searches and views them.
The paths say "services", as customers do; the code says "listings" to avoid confusion
with the application services."""

from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from backend.core.database import DbSession
from backend.modules.auth.dependencies import CurrentUser
from backend.modules.categories.repository import CategoryRepository
from backend.modules.listings.domain import SearchCriteria, SortOrder
from backend.modules.listings.repository import ListingRepository
from backend.modules.listings.schemas import (
    ListingRequest,
    ListingUpdate,
    ListingView,
    OwnListingView,
    SearchResults,
)
from backend.modules.listings.service import ListingService
from backend.modules.pricing.strategies import PricingModel
from backend.modules.providers.repository import ProviderRepository

router = APIRouter(tags=["services"])


def get_listing_service(session: DbSession) -> ListingService:
    return ListingService(
        ListingRepository(session), ProviderRepository(session), CategoryRepository(session)
    )


ListingServiceDep = Annotated[ListingService, Depends(get_listing_service)]


@router.post("/api/services", status_code=status.HTTP_201_CREATED)
def create_listing(
    body: ListingRequest, user: CurrentUser, listings: ListingServiceDep
) -> OwnListingView:
    """Offer a service. Customers see it once your provider profile is verified."""
    return OwnListingView.model_validate(listings.create(user, body.category_id, body.details()))


@router.get("/api/services")
def search_listings(
    listings: ListingServiceDep,
    q: str = "",
    category: str = "",
    city: str = "",
    min_price_paise: int | None = None,
    max_price_paise: int | None = None,
    pricing_model: PricingModel | None = None,
    provider_id: int | None = None,
    sort: SortOrder = SortOrder.RECOMMENDED,
    page: int = 1,
) -> SearchResults:
    """Listings customers can book, 20 per page. `category` is a category's slug."""
    criteria = SearchCriteria(
        keyword=q,
        category_slug=category,
        city=city,
        min_price_paise=min_price_paise,
        max_price_paise=max_price_paise,
        pricing_model=pricing_model,
        provider_id=provider_id,
        sort=sort,
        page=page,
    )
    found, total = listings.search(criteria)
    return SearchResults(
        items=[ListingView.model_validate(listing) for listing in found],
        total=total,
        page=page,
        pages=ceil(total / SearchCriteria.PAGE_SIZE),
    )


@router.get("/api/services/mine")
def list_own_listings(user: CurrentUser, listings: ListingServiceDep) -> list[OwnListingView]:
    """Your listings, including paused ones."""
    return [OwnListingView.model_validate(listing) for listing in listings.mine(user)]


@router.get("/api/services/{listing_id}")
def read_listing(listing_id: int, listings: ListingServiceDep) -> ListingView:
    return ListingView.model_validate(listings.visible(listing_id))


@router.put("/api/services/{listing_id}")
def update_listing(
    listing_id: int, body: ListingUpdate, user: CurrentUser, listings: ListingServiceDep
) -> OwnListingView:
    """Change one of your listings, or pause and resume it with `is_active`."""
    listing = listings.update(user, listing_id, body.category_id, body.details(), body.is_active)
    return OwnListingView.model_validate(listing)


@router.delete("/api/services/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_listing(listing_id: int, user: CurrentUser, listings: ListingServiceDep) -> Response:
    """Take a listing off the platform. It is kept, paused, for past bookings."""
    listings.deactivate(user, listing_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
