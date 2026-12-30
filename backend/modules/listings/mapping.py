"""Maps the Listing class to its table."""

from sqlalchemy import Boolean, Column, Enum, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from backend.core.database import mapper_registry, timestamp_columns
from backend.modules.categories.domain import Category
from backend.modules.listings.domain import Listing
from backend.modules.pricing.strategies import PricingModel
from backend.modules.providers.domain import ProviderProfile

listings_table = Table(
    "listings",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("provider_id", ForeignKey("provider_profiles.id"), nullable=False, index=True),
    Column("category_id", ForeignKey("categories.id"), nullable=False, index=True),
    Column("title", String(100), nullable=False),
    Column("description", String(2000), nullable=False),
    Column(
        "pricing_model",
        Enum(
            PricingModel,
            native_enum=False,
            length=10,
            values_callable=lambda models: [model.value for model in models],
        ),
        nullable=False,
    ),
    Column("price_paise", Integer, nullable=False),
    Column("min_units", Integer, nullable=False),
    Column("max_units", Integer, nullable=False),
    Column("duration_minutes", Integer, nullable=True),
    Column("city", String(60), nullable=False, index=True),
    Column("is_active", Boolean, nullable=False),
    *timestamp_columns(),
)

mapper_registry.map_imperatively(
    Listing,
    listings_table,
    properties={
        "provider": relationship(ProviderProfile, lazy="joined"),
        "category": relationship(Category, lazy="joined"),
    },
)
