"""What a booking costs, line by line. Plain Python."""

from dataclasses import dataclass
from datetime import datetime

from backend.core.money import share_of


@dataclass(frozen=True)
class PriceLine:
    label: str
    amount_paise: int


@dataclass(frozen=True)
class PriceQuote:
    """An immutable price breakdown. In version 1 the only line is the base price;
    taxes, fees and discounts arrive later as more lines (PRD 6.2)."""

    units: int
    unit_price_paise: int
    lines: tuple[PriceLine, ...]
    commission_bps: int
    starts_at: datetime
    ends_at: datetime

    @property
    def base_paise(self) -> int:
        return self.units * self.unit_price_paise

    @property
    def total_paise(self) -> int:
        """What the customer pays."""
        return sum(line.amount_paise for line in self.lines)

    @property
    def commission_paise(self) -> int:
        """The platform's share of the base price (PRD 6.4)."""
        return share_of(self.base_paise, self.commission_bps)

    @property
    def provider_earning_paise(self) -> int:
        return self.base_paise - self.commission_paise
