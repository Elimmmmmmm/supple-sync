"""제품 스키마."""

from decimal import Decimal

from pydantic import BaseModel

from app.schemas.ingredient import IngredientPublic


class ProductIngredientPublic(BaseModel):
    ingredient: IngredientPublic
    amount: Decimal | None
    unit: str | None


class ProductPublic(BaseModel):
    id: int
    brand: str
    name: str
    manufacturer: str | None
    image_url: str | None
    default_doses_per_day: int

    model_config = {"from_attributes": True}


class ProductDetail(ProductPublic):
    ingredients: list[ProductIngredientPublic]


class ProductSearchResponse(BaseModel):
    items: list[ProductPublic]
