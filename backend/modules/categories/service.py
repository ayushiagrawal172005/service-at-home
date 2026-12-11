"""Use cases for browsing the catalogue and for admins managing it."""

from dataclasses import dataclass

from backend.core.errors import ConflictError, NotFoundError
from backend.modules.categories.domain import Category, CategoryDetails, slugify
from backend.modules.categories.repository import CategoryRepository


@dataclass(frozen=True)
class CategoryChanges:
    """Everything an admin can change about a category at once."""

    details: CategoryDetails
    sort_order: int
    is_active: bool


class CategoryService:
    def __init__(self, categories: CategoryRepository) -> None:
        self._categories = categories

    def visible_tree(self) -> list[Category]:
        return [category for category in self._categories.top_level() if category.is_active]

    def visible_category(self, slug: str) -> Category:
        category = self._categories.find_by_slug(slug)
        if category is None or not category.is_visible:
            raise NotFoundError("This category was not found.")
        return category

    def full_tree(self) -> list[Category]:
        return self._categories.top_level()

    def create(self, details: CategoryDetails, parent_id: int | None = None) -> Category:
        self._ensure_name_is_free(details)
        if parent_id is None:
            category = Category(details, sort_order=len(self._categories.top_level()) + 1)
        else:
            category = self._categories.get(parent_id).add_subcategory(details)
        self._categories.save(category)
        return category

    def update(self, category_id: int, changes: CategoryChanges) -> Category:
        category = self._categories.get(category_id)
        self._ensure_name_is_free(changes.details, allowed_owner=category)
        category.update(changes.details)
        category.move_to(changes.sort_order)
        if changes.is_active:
            category.activate()
        else:
            category.deactivate()
        self._categories.save(category)
        return category

    def _ensure_name_is_free(
        self, details: CategoryDetails, allowed_owner: Category | None = None
    ) -> None:
        # Names must be unique across the catalogue, so every category has its own web address.
        existing = self._categories.find_by_slug(slugify(details.name))
        if existing is not None and existing is not allowed_owner:
            raise ConflictError("A category with this name already exists.", field="name")
