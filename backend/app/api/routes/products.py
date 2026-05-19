"""제품 검색 / 상세."""

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import DbSession
from app.models.product import Product, ProductIngredient
from app.schemas.ingredient import IngredientPublic
from app.schemas.product import (
    ProductDetail,
    ProductIngredientPublic,
    ProductPublic,
    ProductSearchResponse,
)

router = APIRouter()


@router.get("/search", response_model=ProductSearchResponse)
def search(
    db: DbSession,
    q: str = Query(min_length=1, max_length=80),
    limit: int = Query(default=20, ge=1, le=50),
) -> ProductSearchResponse:
    rows = db.scalars(
        select(Product)
        .where(Product.search_text.ilike(f"%{q}%"))
        .order_by(Product.brand, Product.name)
        .limit(limit)
    ).all()
    return ProductSearchResponse(items=[ProductPublic.model_validate(p) for p in rows])


@router.get("/{product_id}", response_model=ProductDetail)
def get_product(product_id: int, db: DbSession) -> ProductDetail:
    product = db.scalar(
        select(Product)
        .where(Product.id == product_id)
        .options(
            selectinload(Product.ingredients).selectinload(ProductIngredient.product)
        )
    )
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PRODUCT_NOT_FOUND", "message": "제품을 찾을 수 없습니다."},
        )
    # 성분 조립
    items: list[ProductIngredientPublic] = []
    for pi in product.ingredients:
        if pi.ingredient_id is None:
            continue
        ing = db.get(__import__("app.models.ingredient", fromlist=["Ingredient"]).Ingredient, pi.ingredient_id)
        if ing is None:
            continue
        items.append(
            ProductIngredientPublic(
                ingredient=IngredientPublic.model_validate(ing),
                amount=pi.amount,
                unit=pi.unit,
            )
        )
    return ProductDetail(
        id=product.id,
        brand=product.brand,
        name=product.name,
        manufacturer=product.manufacturer,
        image_url=product.image_url,
        default_doses_per_day=product.default_doses_per_day,
        ingredients=items,
    )
