"""테스트용 공통 픽스처."""

from datetime import time

import pytest

from app.services.schedule_engine import (
    IngredientRef,
    InteractionRule,
    ProfileInput,
    SupplementInput,
)


@pytest.fixture
def default_profile() -> ProfileInput:
    return ProfileInput(
        breakfast_time=time(7, 0),
        lunch_time=time(12, 30),
        dinner_time=time(19, 0),
        bedtime=time(23, 30),
        stomach_sensitivity="normal",
    )


@pytest.fixture
def basic_rules() -> list[InteractionRule]:
    """주요 상호작용 일부만. 03_interactions.json 의 핵심 케이스."""
    return [
        InteractionRule(
            external_id="I-001",
            type="separate_hours",
            severity="warning",
            hours_apart=2,
            advice_ko="칼슘-철분 흡수 저해",
            source="NIH ODS",
            ingredient_a="calcium",
            ingredient_b="iron",
        ),
        InteractionRule(
            external_id="I-006",
            type="synergy",
            severity="info",
            hours_apart=None,
            advice_ko="비타민C가 철분 흡수 촉진",
            source="NIH ODS",
            ingredient_a="vit_c",
            ingredient_b="iron",
        ),
        InteractionRule(
            external_id="I-033",
            type="contraindicated",
            severity="danger",
            hours_apart=None,
            advice_ko="와파린 복용 중 K 보충제 금지",
            source="NIH ODS",
            ingredient_a="vit_k",
            ingredient_b="_warfarin",
        ),
        InteractionRule(
            external_id="I-019",
            type="bedtime",
            severity="info",
            hours_apart=None,
            advice_ko="마그네슘은 취침 전 권장",
            source="NIH ODS",
            ingredient_a="magnesium",
            ingredient_b=None,
        ),
        InteractionRule(
            external_id="I-030",
            type="separate_hours",
            severity="warning",
            hours_apart=1,
            advice_ko="철분과 카페인 1시간 분리",
            source="NIH ODS",
            ingredient_a="iron",
            ingredient_b="_caffeine",
        ),
    ]


@pytest.fixture
def ing_calcium() -> IngredientRef:
    return IngredientRef("calcium", "칼슘", "mineral", "evening_with_meal", False)


@pytest.fixture
def ing_iron() -> IngredientRef:
    return IngredientRef("iron", "철분", "mineral", "morning_fasting", False)


@pytest.fixture
def ing_vit_c() -> IngredientRef:
    return IngredientRef("vit_c", "비타민 C", "vitamin", "split_morning_evening", False)


@pytest.fixture
def ing_vit_d() -> IngredientRef:
    return IngredientRef("vit_d", "비타민 D", "vitamin", "evening_with_meal", True)


@pytest.fixture
def ing_vit_k() -> IngredientRef:
    return IngredientRef("vit_k", "비타민 K", "vitamin", "morning_with_meal", True)


@pytest.fixture
def ing_magnesium() -> IngredientRef:
    return IngredientRef("magnesium", "마그네슘", "mineral", "bedtime", False)


@pytest.fixture
def ing_probiotics() -> IngredientRef:
    return IngredientRef("probiotics", "유산균", "probiotic", "morning_fasting", False)


@pytest.fixture
def ing_omega3() -> IngredientRef:
    return IngredientRef("omega3", "오메가-3", "omega", "split_morning_evening", True)
