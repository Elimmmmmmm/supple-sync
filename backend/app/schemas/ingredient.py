"""성분 / 상호작용 스키마."""

from pydantic import BaseModel


class IngredientPublic(BaseModel):
    id: int
    slug: str
    name_ko: str
    name_en: str
    category: str
    default_slot: str
    fat_soluble: bool

    model_config = {"from_attributes": True}


class IngredientSearchItem(IngredientPublic):
    aliases_matched: list[str] = []


class IngredientSearchResponse(BaseModel):
    items: list[IngredientSearchItem]


class InteractionPublic(BaseModel):
    interaction_id: str
    type: str
    severity: str
    hours_apart: int | None
    ingredient_a: IngredientPublic
    ingredient_b: IngredientPublic | None
    advice_ko: str
    source: str
    confidence: str
