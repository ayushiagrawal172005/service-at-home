"""Category endpoints: browsing is open to everyone; changes are for admins."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from backend.core.database import DbSession
from backend.modules.admin.audit_log import AuditLog
from backend.modules.auth.dependencies import CurrentAdmin
from backend.modules.categories.domain import CategoryDetails
from backend.modules.categories.repository import CategoryRepository
from backend.modules.categories.schemas import (
    AdminCategoryView,
    CategoryUpdate,
    CategoryView,
    NewCategory,
)
from backend.modules.categories.service import CategoryChanges, CategoryService

router = APIRouter(tags=["categories"])


def get_category_service(session: DbSession) -> CategoryService:
    return CategoryService(CategoryRepository(session), AuditLog(session))


CategoryServiceDep = Annotated[CategoryService, Depends(get_category_service)]


@router.get("/api/categories")
def list_categories(categories: CategoryServiceDep) -> list[CategoryView]:
    """The catalogue customers browse."""
    return [CategoryView.of(category) for category in categories.visible_tree()]


@router.get("/api/categories/{slug}")
def read_category(slug: str, categories: CategoryServiceDep) -> CategoryView:
    return CategoryView.of(categories.visible_category(slug))


@router.get("/api/admin/categories")
def list_all_categories(
    admin: CurrentAdmin, categories: CategoryServiceDep
) -> list[AdminCategoryView]:
    """Every category, including disabled ones."""
    return [AdminCategoryView.of(category) for category in categories.full_tree()]


@router.post("/api/admin/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    body: NewCategory, admin: CurrentAdmin, categories: CategoryServiceDep
) -> AdminCategoryView:
    """Add a category, or a subcategory when `parent_id` is given."""
    details = CategoryDetails.create(
        name=body.name, description=body.description, commission_bps=body.commission_bps
    )
    return AdminCategoryView.of(categories.create(admin, details, body.parent_id))


@router.put("/api/admin/categories/{category_id}")
def update_category(
    category_id: int, body: CategoryUpdate, admin: CurrentAdmin, categories: CategoryServiceDep
) -> AdminCategoryView:
    """Rename, reorder, enable or disable a category, or set its commission."""
    details = CategoryDetails.create(
        name=body.name, description=body.description, commission_bps=body.commission_bps
    )
    changes = CategoryChanges(details, sort_order=body.sort_order, is_active=body.is_active)
    return AdminCategoryView.of(categories.update(admin, category_id, changes))
