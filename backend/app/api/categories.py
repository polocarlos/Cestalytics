"""Categorías y criterio de primera necesidad."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.api.dependencies import SessionDependency
from app.db.models import Category

router = APIRouter(prefix="/categories")


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    name: str
    group_name: str
    is_essential: bool


class CategoryUpdate(BaseModel):
    is_essential: bool


@router.get("")
def list_categories(session: SessionDependency) -> list[CategoryResponse]:
    query = select(Category).order_by(Category.sort_order)
    return [CategoryResponse.model_validate(category) for category in session.scalars(query)]


@router.patch("/{category_id}")
def update_category(
    category_id: int, changes: CategoryUpdate, session: SessionDependency
) -> CategoryResponse:
    """Cambia si la categoría cuenta como primera necesidad."""
    category = session.get(Category, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esta categoría no existe.")
    category.is_essential = changes.is_essential
    session.commit()
    return CategoryResponse.model_validate(category)
