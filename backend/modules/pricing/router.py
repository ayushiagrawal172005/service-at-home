"""The price quote endpoint: what a booking would cost, before the customer books."""

from fastapi import APIRouter

from backend.modules.listings.router import ListingServiceDep
from backend.modules.pricing.schemas import QuoteRequest, QuoteView

router = APIRouter(tags=["pricing"])


@router.post("/api/bookings/quote")
def quote_booking(body: QuoteRequest, listings: ListingServiceDep) -> QuoteView:
    """The full price of booking a service for this many hours, days or jobs.
    `units` is 1 for a fixed-price job. No login needed: prices are public."""
    return QuoteView.model_validate(listings.quote(body.listing_id, body.starts_at, body.units))
