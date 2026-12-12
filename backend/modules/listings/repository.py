"""The only place that queries saved listings, including customer search."""

from typing import Any

from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.orm import Session

from backend.core.errors import NotFoundError
from backend.modules.categories.mapping import categories_table
from backend.modules.listings.domain import Listing, SearchCriteria, SortOrder
from backend.modules.listings.mapping import listings_table
from backend.modules.providers.domain import VerificationStatus
from backend.modules.providers.mapping import provider_profiles_table

NOT_FOUND = "This service was not found."

parent_categories_table = categories_table.alias("parent_category")
listing = listings_table.c
provider = provider_profiles_table.c
category = categories_table.c
parent = parent_categories_table.c

SORTING: dict[SortOrder, tuple[ColumnElement[Any], ...]] = {
    # Until customers can leave reviews, longer-verified providers come first.
    SortOrder.RECOMMENDED: (provider.verified_on.asc(), listing.id.desc()),
    SortOrder.PRICE_LOW: (listing.price_paise.asc(), listing.id.desc()),
    SortOrder.PRICE_HIGH: (listing.price_paise.desc(), listing.id.desc()),
    SortOrder.EXPERIENCE: (provider.years_experience.desc(), listing.id.desc()),
    SortOrder.NEWEST: (listing.id.desc(),),
}


class ListingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, listing: Listing) -> None:
        self._session.add(listing)
        self._session.flush()  # assigns the id

    def get(self, listing_id: int) -> Listing:
        found = self._session.get(Listing, listing_id)
        if found is None:
            raise NotFoundError(NOT_FOUND)
        return found

    def of_provider(self, provider_id: int) -> list[Listing]:
        query = (
            select(Listing).where(listing.provider_id == provider_id).order_by(listing.id.desc())
        )
        return list(self._session.scalars(query))

    def search(self, criteria: SearchCriteria) -> tuple[list[Listing], int]:
        """One page of matching listings customers can see, and how many match in all."""
        query = _matching(criteria)
        total = self._session.scalar(select(func.count()).select_from(query.subquery())) or 0
        page = (
            query.order_by(*SORTING[criteria.sort])
            .offset((criteria.page - 1) * criteria.PAGE_SIZE)
            .limit(criteria.PAGE_SIZE)
        )
        return list(self._session.scalars(page)), total


def _matching(criteria: SearchCriteria) -> Select[Listing]:
    query = (
        select(Listing)
        .join(provider_profiles_table, provider.id == listing.provider_id)
        .join(categories_table, category.id == listing.category_id)
        .outerjoin(parent_categories_table, parent.id == category.parent_id)
        .where(
            listing.is_active,
            provider.status == VerificationStatus.VERIFIED,
            category.is_active,
            or_(parent.id.is_(None), parent.is_active),
        )
    )
    if keyword := criteria.keyword.strip():
        pattern = f"%{_escape_like(keyword)}%"
        query = query.where(
            or_(
                listing.title.ilike(pattern, escape="\\"),
                listing.description.ilike(pattern, escape="\\"),
                category.name.ilike(pattern, escape="\\"),
            )
        )
    if criteria.category_slug:
        query = query.where(
            or_(category.slug == criteria.category_slug, parent.slug == criteria.category_slug)
        )
    if city := criteria.city.strip():
        query = query.where(func.lower(listing.city) == city.lower())
    if criteria.min_price_paise is not None:
        query = query.where(listing.price_paise >= criteria.min_price_paise)
    if criteria.max_price_paise is not None:
        query = query.where(listing.price_paise <= criteria.max_price_paise)
    if criteria.pricing_model is not None:
        query = query.where(listing.pricing_model == criteria.pricing_model)
    if criteria.provider_id is not None:
        query = query.where(listing.provider_id == criteria.provider_id)
    return query


def _escape_like(text: str) -> str:
    """Searching for "50%" should find "50%", not treat % as a wildcard."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
