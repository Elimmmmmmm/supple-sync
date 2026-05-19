"""사용자 영양제 입력/출력 스키마."""

from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.schemas.ingredient import IngredientPublic
from app.schemas.product import ProductPublic


class IngredientInput(BaseModel):
    slug: str
    amount: Decimal | None = None
    unit: str | None = None


class SupplementCreate(BaseModel):
    """제품 선택 OR 직접 입력. 둘 중 하나는 반드시."""

    product_id: int | None = None
    custom_name: str | None = Field(default=None, max_length=120)
    doses_per_day: int = Field(default=1, ge=1, le=6)
    preferred_timing: str | None = Field(
        default=None, pattern="^(with_meal|fasting|auto)$"
    )
    notes: str | None = None
    ingredients: list[IngredientInput] = []

    @model_validator(mode="after")
    def check_source(self) -> "SupplementCreate":
        if self.product_id is None:
            if not self.custom_name:
                raise ValueError("product_id 또는 custom_name 중 하나는 필수입니다.")
            if not self.ingredients:
                raise ValueError("직접 입력 영양제는 성분을 1개 이상 지정해야 합니다.")
        return self


class SupplementUpdate(BaseModel):
    custom_name: str | None = Field(default=None, max_length=120)
    doses_per_day: int | None = Field(default=None, ge=1, le=6)
    preferred_timing: str | None = Field(
        default=None, pattern="^(with_meal|fasting|auto)$"
    )
    notes: str | None = None


class SupplementIngredientPublic(BaseModel):
    ingredient: IngredientPublic
    amount: Decimal | None
    unit: str | None


class SupplementPublic(BaseModel):
    id: int
    custom_name: str | None
    doses_per_day: int
    preferred_timing: str | None
    notes: str | None
    product: ProductPublic | None
    ingredients: list[SupplementIngredientPublic]

    model_config = {"from_attributes": True}


class SupplementListResponse(BaseModel):
    items: list[SupplementPublic]
