"""Request and response bodies of the service listing endpoints. Prices are whole paise."""

from datetime import date

from pydantic import BaseModel, ConfigDict

from backend.modules.listings.domain import ListingDetails
from backend.modules.pricing.strategies import PricingModel


class ListingRequest(BaseModel):
    category_id: int
    title: str
    description: str
    pricing_model: PricingModel
    price_paise: int
    min_units: int = 1
    max_units: int = 1
    duration_minutes: int | None = None
    city: str

    def details(self) -> ListingDetails:
        return ListingDetails.create(**self.model_dump(exclude={"category_id", "is_active"}))


class ListingUpdate(ListingRequest):
    is_active: bool = True


class CategorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str


class ProviderSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str
    title: str
    years_experience: int
    verified_on: date | None


class ListingView(BaseModel):
    """What customers see about a listing."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    pricing_model: PricingModel
    price_paise: int
    min_units: int
    max_units: int
    duration_minutes: int | None
    city: str
    category: CategorySummary
    provider: ProviderSummary


class OwnListingView(ListingView):
    """What the provider sees: also whether customers can see it right now."""

    is_active: bool
    is_visible: bool


class SearchResults(BaseModel):
    items: list[ListingView]
    total: int
    page: int
    pages: int
