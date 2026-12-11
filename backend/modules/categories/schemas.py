"""Request and response bodies of the category endpoints."""

from pydantic import BaseModel

from backend.modules.categories.domain import Category


class CategoryView(BaseModel):
    """What customers see: active categories only."""

    id: int
    name: str
    slug: str
    description: str
    subcategories: list["CategoryView"]

    @classmethod
    def of(cls, category: Category) -> "CategoryView":
        return cls(
            id=category.id,
            name=category.name,
            slug=category.slug,
            description=category.description,
            subcategories=[cls.of(sub) for sub in category.subcategories if sub.is_active],
        )


class AdminCategoryView(BaseModel):
    """What admins see: every category, with its settings."""

    id: int
    name: str
    slug: str
    description: str
    is_active: bool
    sort_order: int
    commission_bps: int | None
    subcategories: list["AdminCategoryView"]

    @classmethod
    def of(cls, category: Category) -> "AdminCategoryView":
        return cls(
            id=category.id,
            name=category.name,
            slug=category.slug,
            description=category.description,
            is_active=category.is_active,
            sort_order=category.sort_order,
            commission_bps=category.commission_bps,
            subcategories=[cls.of(sub) for sub in category.subcategories],
        )


class NewCategory(BaseModel):
    name: str
    description: str = ""
    parent_id: int | None = None
    commission_bps: int | None = None


class CategoryUpdate(BaseModel):
    name: str
    description: str
    sort_order: int
    is_active: bool
    commission_bps: int | None
