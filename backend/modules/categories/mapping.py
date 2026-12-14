"""Maps the Category class to the categories table."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from backend.core.database import mapper_registry, timestamp_columns
from backend.modules.categories.domain import Category

categories_table = Table(
    "categories",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("parent_id", ForeignKey("categories.id"), nullable=True, index=True),
    Column("name", String(60), nullable=False),
    Column("slug", String(70), nullable=False, unique=True),
    Column("description", String(300), nullable=False),
    Column("is_active", Boolean, nullable=False),
    Column("commission_bps", Integer, nullable=True),
    Column("sort_order", Integer, nullable=False),
    *timestamp_columns(),
)

SORTING = (categories_table.c.sort_order, categories_table.c.name)

mapper_registry.map_imperatively(
    Category,
    categories_table,
    properties={
        "subcategories": relationship(Category, back_populates="parent", order_by=SORTING),
        "parent": relationship(
            Category, back_populates="subcategories", remote_side=[categories_table.c.id]
        ),
    },
)
