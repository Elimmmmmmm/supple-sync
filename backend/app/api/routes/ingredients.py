"""성분 검색 / 단건 조회."""

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.core.deps import DbSession
from app.models.ingredient import Ingredient, IngredientAlias
from app.schemas.ingredient import (
    IngredientPublic,
    IngredientSearchItem,
    IngredientSearchResponse,
)

router = APIRouter()


@router.get("/search", response_model=IngredientSearchResponse)
def search(
    db: DbSession,
    q: str = Query(min_length=1, max_length=50),
    limit: int = Query(default=20, ge=1, le=50),
) -> IngredientSearchResponse:
    """한글/영문/alias trigram 검색."""
    # 외부 성분(_caffeine, _alcohol 등)은 검색 결과에서 제외
    base = select(Ingredient).where(~Ingredient.slug.like("_%"))

    # 정확 prefix + trigram similarity 조합
    rows = db.scalars(
        base.outerjoin(IngredientAlias, IngredientAlias.ingredient_id == Ingredient.id)
        .where(
            or_(
                Ingredient.name_ko.ilike(f"%{q}%"),
                Ingredient.name_en.ilike(f"%{q}%"),
                IngredientAlias.alias.ilike(f"%{q}%"),
            )
        )
        .distinct()
        .options(selectinload(Ingredient.aliases))
        .limit(limit)
    ).all()

    items: list[IngredientSearchItem] = []
    q_lower = q.lower()
    for ing in rows:
        matched = [
            a.alias
            for a in ing.aliases
            if q_lower in a.alias.lower() and a.alias != ing.name_ko
        ]
        items.append(
            IngredientSearchItem(
                id=ing.id,
                slug=ing.slug,
                name_ko=ing.name_ko,
                name_en=ing.name_en,
                category=ing.category,
                default_slot=ing.default_slot,
                fat_soluble=ing.fat_soluble,
                aliases_matched=matched,
            )
        )
    # 정확 prefix를 우선 정렬
    items.sort(
        key=lambda x: (
            0 if x.name_ko.lower().startswith(q_lower) else 1,
            x.name_ko,
        )
    )
    return IngredientSearchResponse(items=items)


@router.get("/{slug}", response_model=IngredientPublic)
def get_ingredient(slug: str, db: DbSession) -> IngredientPublic:
    ing = db.scalar(select(Ingredient).where(Ingredient.slug == slug))
    if ing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "INGREDIENT_NOT_FOUND", "message": "성분을 찾을 수 없습니다."},
        )
    return IngredientPublic.model_validate(ing)
