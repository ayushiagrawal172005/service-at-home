"""Request and response bodies of the price quote endpoint. Amounts are whole paise."""

from pydantic import AwareDatetime, BaseModel, ConfigDict


class QuoteRequest(BaseModel):
    listing_id: int
    starts_at: AwareDatetime
    units: int = 1


class PriceLineView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    label: str
    amount_paise: int


class QuoteView(BaseModel):
    """What the customer pays. The platform's commission is not shown to customers."""

    model_config = ConfigDict(from_attributes=True)

    units: int
    unit_price_paise: int
    lines: list[PriceLineView]
    total_paise: int
    starts_at: AwareDatetime
    ends_at: AwareDatetime
