"""사용자 영양제 CRUD."""

from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DbSession
from app.models.ingredient import Ingredient
from app.models.product import Product, ProductIngredient
from app.models.user_supplement import UserSupplement, UserSupplementIngredient
from app.schemas.ingredient import IngredientPublic
from app.schemas.product import ProductPublic
from app.schemas.supplement import (
    SupplementCreate,
    SupplementIngredientPublic,
    SupplementListResponse,
    SupplementPublic,
    SupplementUpdate,
)

router = APIRouter()


def _to_public(supp: UserSupplement, db) -> SupplementPublic:
    ingredients: list[SupplementIngredientPublic] = []

    if supp.product_id is not None:
        for pi in supp.product.ingredients if supp.product else []:
            ing = db.get(Ingredient, pi.ingredient_id)
            if ing is None:
                continue
            ingredients.append(
                SupplementIngredientPublic(
                    ingredient=IngredientPublic.model_validate(ing),
                    amount=pi.amount,
                    unit=pi.unit,
                )
            )
    else:
        for usi in supp.direct_ingredients:
            ingredients.append(
                SupplementIngredientPublic(
                    ingredient=IngredientPublic.model_validate(usi.ingredient),
                    amount=usi.amount,
                    unit=usi.unit,
                )
            )

    return SupplementPublic(
        id=supp.id,
        custom_name=supp.custom_name,
        doses_per_day=supp.doses_per_day,
        preferred_timing=supp.preferred_timing,
        notes=supp.notes,
        product=ProductPublic.model_validate(supp.product) if supp.product else None,
        ingredients=ingredients,
    )


@router.get("", response_model=SupplementListResponse)
def list_supplements(user: CurrentUser, db: DbSession) -> SupplementListResponse:
    rows = db.scalars(
        select(UserSupplement)
        .where(UserSupplement.user_id == user.id)
        .where(UserSupplement.archived.is_(False))
        .options(
            selectinload(UserSupplement.product).selectinload(Product.ingredients),
            selectinload(UserSupplement.direct_ingredients).selectinload(
                UserSupplementIngredient.ingredient
            ),
        )
        .order_by(UserSupplement.created_at.desc())
    ).all()
    return SupplementListResponse(items=[_to_public(s, db) for s in rows])


@router.post("", response_model=SupplementPublic, status_code=status.HTTP_201_CREATED)
def create_supplement(
    payload: SupplementCreate, user: CurrentUser, db: DbSession
) -> SupplementPublic:
    supp = UserSupplement(
        user_id=user.id,
        product_id=payload.product_id,
        custom_name=payload.custom_name,
        doses_per_day=payload.doses_per_day,
        preferred_timing=payload.preferred_timing,
        notes=payload.notes,
    )
    db.add(supp)
    db.flush()

    if payload.product_id is None:
        # 직접 입력 ingredients
        for ing_in in payload.ingredients:
            ing = db.scalar(select(Ingredient).where(Ingredient.slug == ing_in.slug))
            if ing is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "code": "UNKNOWN_INGREDIENT",
                        "message": f"알 수 없는 성분: {ing_in.slug}",
                    },
                )
            db.add(
                UserSupplementIngredient(
                    user_supplement_id=supp.id,
                    ingredient_id=ing.id,
                    amount=Decimal(str(ing_in.amount)) if ing_in.amount is not None else None,
                    unit=ing_in.unit,
                )
            )
    else:
        product = db.get(Product, payload.product_id)
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PRODUCT_NOT_FOUND", "message": "제품을 찾을 수 없습니다."},
            )

    db.commit()
    db.refresh(supp)
    # eager load 다시
    supp = db.scalar(
        select(UserSupplement)
        .where(UserSupplement.id == supp.id)
        .options(
            selectinload(UserSupplement.product).selectinload(Product.ingredients),
            selectinload(UserSupplement.direct_ingredients).selectinload(
                UserSupplementIngredient.ingredient
            ),
        )
    )
    return _to_public(supp, db)


@router.get("/{supp_id}", response_model=SupplementPublic)
def get_supplement(
    supp_id: int, user: CurrentUser, db: DbSession
) -> SupplementPublic:
    supp = db.scalar(
        select(UserSupplement)
        .where(UserSupplement.id == supp_id)
        .where(UserSupplement.user_id == user.id)
        .options(
            selectinload(UserSupplement.product).selectinload(Product.ingredients),
            selectinload(UserSupplement.direct_ingredients).selectinload(
                UserSupplementIngredient.ingredient
            ),
        )
    )
    if supp is None or supp.archived:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return _to_public(supp, db)


@router.patch("/{supp_id}", response_model=SupplementPublic)
def update_supplement(
    supp_id: int,
    payload: SupplementUpdate,
    user: CurrentUser,
    db: DbSession,
) -> SupplementPublic:
    supp = db.scalar(
        select(UserSupplement)
        .where(UserSupplement.id == supp_id)
        .where(UserSupplement.user_id == user.id)
    )
    if supp is None or supp.archived:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(supp, field, value)
    db.commit()
    db.refresh(supp)
    supp = db.scalar(
        select(UserSupplement)
        .where(UserSupplement.id == supp.id)
        .options(
            selectinload(UserSupplement.product).selectinload(Product.ingredients),
            selectinload(UserSupplement.direct_ingredients).selectinload(
                UserSupplementIngredient.ingredient
            ),
        )
    )
    return _to_public(supp, db)


@router.delete("/{supp_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplement(supp_id: int, user: CurrentUser, db: DbSession) -> None:
    supp = db.scalar(
        select(UserSupplement)
        .where(UserSupplement.id == supp_id)
        .where(UserSupplement.user_id == user.id)
    )
    if supp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    supp.archived = True
    db.commit()
