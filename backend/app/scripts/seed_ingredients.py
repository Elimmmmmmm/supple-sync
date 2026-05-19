"""
시드 임포트 스크립트.

ingredients.json (성분 + 50건 상호작용) + products.json (초기 제품 20여 개) 를
DB에 로드합니다. 멱등성(idempotent): slug / external_id 기반 upsert.

사용:
    python -m app.scripts.seed_ingredients
"""

from __future__ import annotations

import json
import logging
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.ingredient import (
    Ingredient,
    IngredientAlias,
    IngredientInteraction,
)
from app.models.product import Product, ProductIngredient

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)

SEEDS_DIR = Path(__file__).resolve().parent.parent / "seeds"


def load_json(name: str) -> dict:
    path = SEEDS_DIR / name
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def upsert_ingredients(db: Session, data: dict) -> dict[str, int]:
    """slug → ingredient_id 맵 반환."""
    slug_to_id: dict[str, int] = {}
    for item in data["ingredients"]:
        slug = item["slug"]
        ing = db.scalar(select(Ingredient).where(Ingredient.slug == slug))
        if ing is None:
            ing = Ingredient(
                slug=slug,
                name_ko=item["name_ko"],
                name_en=item["name_en"],
                category=item["category"],
                default_slot=item["default_slot"],
                fat_soluble=item.get("fat_soluble", False),
            )
            db.add(ing)
            db.flush()
            log.info("ingredient ADDED %s", slug)
        else:
            ing.name_ko = item["name_ko"]
            ing.name_en = item["name_en"]
            ing.category = item["category"]
            ing.default_slot = item["default_slot"]
            ing.fat_soluble = item.get("fat_soluble", False)

        slug_to_id[slug] = ing.id

        # aliases (delete-then-insert 방식: 단순 + 안전)
        db.query(IngredientAlias).filter_by(ingredient_id=ing.id).delete()
        for alias in item.get("aliases", []):
            db.add(IngredientAlias(ingredient_id=ing.id, alias=alias))
        # 자기 자신의 한글명도 alias로 등록 (검색 편의)
        db.add(IngredientAlias(ingredient_id=ing.id, alias=item["name_ko"]))

    db.commit()
    log.info("ingredients upserted: %d", len(slug_to_id))
    return slug_to_id


def upsert_interactions(
    db: Session, data: dict, slug_to_id: dict[str, int]
) -> int:
    count = 0
    for it in data["interactions"]:
        ext = it["id"]
        ing_a = slug_to_id.get(it["a"])
        ing_b = slug_to_id.get(it["b"]) if it.get("b") else None
        if ing_a is None:
            log.warning("interaction %s: unknown slug %s, skipping", ext, it["a"])
            continue

        row = db.scalar(
            select(IngredientInteraction).where(IngredientInteraction.external_id == ext)
        )
        if row is None:
            row = IngredientInteraction(external_id=ext)
            db.add(row)
        row.ingredient_a_id = ing_a
        row.ingredient_b_id = ing_b
        row.type = it["type"]
        row.severity = it["severity"]
        row.hours_apart = it.get("hours_apart")
        row.advice_ko = it["advice_ko"]
        row.source = it["source"]
        row.confidence = it.get("confidence", "B")
        row.applies_to_extra = it.get("applies_to")
        count += 1
    db.commit()
    log.info("interactions upserted: %d", count)
    return count


def upsert_products(db: Session, data: dict, slug_to_id: dict[str, int]) -> int:
    count = 0
    for p in data["products"]:
        prod = db.scalar(
            select(Product).where(Product.brand == p["brand"], Product.name == p["name"])
        )
        if prod is None:
            prod = Product(brand=p["brand"], name=p["name"])
            db.add(prod)
            db.flush()
        prod.manufacturer = p.get("manufacturer")
        prod.default_doses_per_day = p.get("default_doses_per_day", 1)
        prod.search_text = f"{p['brand']} {p['name']}"

        # 성분 재구성
        db.query(ProductIngredient).filter_by(product_id=prod.id).delete()
        for pi in p.get("ingredients", []):
            ing_id = slug_to_id.get(pi["slug"])
            if ing_id is None:
                log.warning(
                    "product %s/%s: unknown slug %s",
                    p["brand"],
                    p["name"],
                    pi["slug"],
                )
                continue
            db.add(
                ProductIngredient(
                    product_id=prod.id,
                    ingredient_id=ing_id,
                    amount=Decimal(str(pi["amount"])) if pi.get("amount") is not None else None,
                    unit=pi.get("unit"),
                )
            )
        count += 1
    db.commit()
    log.info("products upserted: %d", count)
    return count


def main() -> None:
    ingredients_data = load_json("ingredients.json")
    products_data = load_json("products.json")
    with SessionLocal() as db:
        slug_to_id = upsert_ingredients(db, ingredients_data)
        upsert_interactions(db, ingredients_data, slug_to_id)
        upsert_products(db, products_data, slug_to_id)
    log.info("seed complete")


if __name__ == "__main__":
    main()
