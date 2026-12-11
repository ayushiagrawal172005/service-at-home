"""The only place that queries saved categories."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.errors import NotFoundError
from backend.modules.categories.domain import Category
from backend.modules.categories.mapping import SORTING, categories_table


class CategoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, category: Category) -> None:
        self._session.add(category)
        self._session.flush()  # assigns ids

    def get(self, category_id: int) -> Category:
        category = self._session.get(Category, category_id)
        if category is None:
            raise NotFoundError("This category was not found.")
        return category

    def find_by_slug(self, slug: str) -> Category | None:
        query = select(Category).where(categories_table.c.slug == slug)
        return self._session.scalars(query).one_or_none()

    def top_level(self) -> list[Category]:
        query = select(Category).where(categories_table.c.parent_id.is_(None)).order_by(*SORTING)
        return list(self._session.scalars(query))
