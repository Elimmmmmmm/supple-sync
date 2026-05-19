"""
시간표 자동 배치 엔진 단위 테스트.

스펙 문서 9-1 의 시나리오 10건.
"""

from datetime import time

import pytest

from app.services.schedule_engine import (
    SLOT_BEDTIME,
    SLOT_DINNER_WITH_MEAL,
    SLOT_LUNCH_WITH_MEAL,
    SLOT_MORNING_FASTING,
    SLOT_MORNING_WITH_MEAL,
    IngredientRef,
    InteractionRule,
    ProfileInput,
    SupplementInput,
    compute_slot_times,
    place_supplements,
)


# --- 시나리오 1: 영양제 0개 ---


def test_empty_supplements_returns_empty_slots(default_profile, basic_rules):
    result = place_supplements(default_profile, [], basic_rules)
    assert result.total_doses == 0
    assert result.conflicts == 0
    assert result.warnings == 0
    assert all(s.items == [] for s in result.slots)


# --- 시나리오 2: 비타민 D 단독 → 저녁 식후 ---


def test_vitamin_d_alone_goes_to_dinner(default_profile, basic_rules, ing_vit_d):
    supp = SupplementInput(
        id=1,
        display_name="비타민 D 1000IU",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_vit_d],
    )
    result = place_supplements(default_profile, [supp], basic_rules)
    slot = _find_slot(result, SLOT_DINNER_WITH_MEAL)
    assert len(slot.items) == 1
    assert slot.items[0].display_name == "비타민 D 1000IU"


# --- 시나리오 3: 칼슘 + 철분 → 자동 분리 ---


def test_calcium_iron_auto_separated(
    default_profile, basic_rules, ing_calcium, ing_iron
):
    calcium_supp = SupplementInput(
        id=1,
        display_name="칼슘 500mg",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_calcium],
    )
    iron_supp = SupplementInput(
        id=2,
        display_name="철분 30mg",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_iron],
    )
    result = place_supplements(default_profile, [calcium_supp, iron_supp], basic_rules)

    # 둘이 다른 슬롯에 있어야 함
    calcium_slot = _slot_of(result, 1)
    iron_slot = _slot_of(result, 2)
    assert calcium_slot != iron_slot
    assert result.conflicts == 1


# --- 시나리오 4: 마그네슘 → 취침 전 자동 ---


def test_magnesium_goes_to_bedtime(default_profile, basic_rules, ing_magnesium):
    supp = SupplementInput(
        id=1,
        display_name="마그네슘 200mg",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_magnesium],
    )
    result = place_supplements(default_profile, [supp], basic_rules)
    slot = _find_slot(result, SLOT_BEDTIME)
    assert len(slot.items) == 1


# --- 시나리오 5: 와파린 시뮬레이션 (단독 vit_k가 danger 경고를 가지면 OK) ---


def test_vitamin_k_with_warfarin_rule_attaches_warning(
    default_profile, ing_vit_k
):
    rules = [
        InteractionRule(
            external_id="I-033",
            type="contraindicated",
            severity="danger",
            hours_apart=None,
            advice_ko="와파린 복용자는 K 임의 시작/중단 금지",
            source="NIH ODS",
            ingredient_a="vit_k",
            ingredient_b="_warfarin",
        )
    ]
    # _warfarin은 가상의 외부 성분. 사용자에게 항상 표시되어야 함 (단일 가이드처럼)
    supp = SupplementInput(
        id=1,
        display_name="비타민 K2 MK-7",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_vit_k],
    )
    result = place_supplements(default_profile, [supp], rules)
    item = result.slots[1].items[0] if result.slots[1].items else result.slots[0].items[0]
    # 외부 성분 규칙은 STEP 7의 외부 요인 로직에서 부착
    assert any(
        w.get("interaction_id") == "I-033" and w.get("severity") == "danger"
        for w in item.warnings
    )


# --- 시나리오 6: 위장 민감 + 공복 영양제 → 식후로 이동 (유산균 제외) ---


def test_sensitive_stomach_moves_iron_to_with_meal(
    default_profile, basic_rules, ing_iron, ing_probiotics
):
    profile = ProfileInput(
        breakfast_time=time(7, 0),
        lunch_time=time(12, 30),
        dinner_time=time(19, 0),
        bedtime=time(23, 30),
        stomach_sensitivity="very_sensitive",
    )
    iron_supp = SupplementInput(
        id=1,
        display_name="철분",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_iron],
    )
    prob_supp = SupplementInput(
        id=2,
        display_name="유산균",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_probiotics],
    )
    result = place_supplements(profile, [iron_supp, prob_supp], basic_rules)

    iron_slot = _slot_of(result, 1)
    prob_slot = _slot_of(result, 2)
    # 매우 민감 → 철분이 식후로
    assert iron_slot == SLOT_MORNING_WITH_MEAL
    # 유산균은 공복 유지
    assert prob_slot == SLOT_MORNING_FASTING


# --- 시나리오 7: 1일 2회 영양제 분할 배치 ---


def test_twice_daily_supplement_split(default_profile, basic_rules, ing_omega3):
    supp = SupplementInput(
        id=1,
        display_name="오메가-3",
        doses_per_day=2,
        preferred_timing=None,
        ingredients=[ing_omega3],
    )
    result = place_supplements(default_profile, [supp], basic_rules)
    morning_items = _find_slot(result, SLOT_MORNING_WITH_MEAL).items
    dinner_items = _find_slot(result, SLOT_DINNER_WITH_MEAL).items
    assert any(it.supplement_id == 1 and it.dose_sequence == 1 for it in morning_items)
    assert any(it.supplement_id == 1 and it.dose_sequence == 2 for it in dinner_items)


# --- 시나리오 8: 1일 3회 → 아침/점심/저녁 ---


def test_thrice_daily_supplement_uses_lunch_slot(default_profile, basic_rules, ing_vit_c):
    supp = SupplementInput(
        id=1,
        display_name="비타민 C 3회",
        doses_per_day=3,
        preferred_timing=None,
        ingredients=[ing_vit_c],
    )
    result = place_supplements(default_profile, [supp], basic_rules)
    # 점심 슬롯이 활성화되어야 함
    lunch = _find_slot(result, SLOT_LUNCH_WITH_MEAL)
    assert any(it.supplement_id == 1 for it in lunch.items)


# --- 시나리오 9: 비타민C + 철분 시너지 → 같은 슬롯 유지 ---


def test_vitamin_c_with_iron_synergy_keeps_together(
    default_profile, basic_rules, ing_vit_c, ing_iron
):
    # 비타민 C가 철분 보충제에 함께 들어 있는 케이스 (한 영양제 안)
    supp = SupplementInput(
        id=1,
        display_name="철분 + 비타민C 보충제",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_iron, ing_vit_c],
    )
    result = place_supplements(default_profile, [supp], basic_rules)
    item = next(
        it for s in result.slots for it in s.items if it.supplement_id == 1
    )
    # 시너지(I-006) info 카드가 부착되어야 함
    assert any(w.get("interaction_id") == "I-006" for w in item.warnings)


# --- 시나리오 10: 사용자 명시 선호 우선 (공복 강제) ---


def test_user_preference_fasting_overrides_default(
    default_profile, basic_rules, ing_omega3
):
    # 오메가3는 기본 식후. 사용자가 fasting 명시하면 공복으로 이동.
    supp = SupplementInput(
        id=1,
        display_name="오메가-3 (공복 선호)",
        doses_per_day=1,
        preferred_timing="fasting",
        ingredients=[ing_omega3],
    )
    result = place_supplements(default_profile, [supp], basic_rules)
    assert _slot_of(result, 1) == SLOT_MORNING_FASTING


# --- 보너스: 슬롯 시간 계산 ---


def test_compute_slot_times(default_profile):
    times = compute_slot_times(default_profile)
    assert times[SLOT_MORNING_FASTING] == "06:30"
    assert times[SLOT_MORNING_WITH_MEAL] == "07:30"
    assert times[SLOT_DINNER_WITH_MEAL] == "19:30"
    assert times[SLOT_BEDTIME] == "23:00"


# --- 보너스: 철분 + 카페인 외부 경고 부착 ---


def test_iron_caffeine_warning_attached(default_profile, basic_rules, ing_iron):
    supp = SupplementInput(
        id=1,
        display_name="철분",
        doses_per_day=1,
        preferred_timing=None,
        ingredients=[ing_iron],
    )
    result = place_supplements(default_profile, [supp], basic_rules)
    item = next(it for s in result.slots for it in s.items if it.supplement_id == 1)
    assert any(w.get("interaction_id") == "I-030" for w in item.warnings)


# --- 헬퍼 ---


def _find_slot(result, key):
    for s in result.slots:
        if s.key == key:
            return s
    raise AssertionError(f"slot {key} not found in {[s.key for s in result.slots]}")


def _slot_of(result, supplement_id: int) -> str:
    for s in result.slots:
        for it in s.items:
            if it.supplement_id == supplement_id:
                return s.key
    raise AssertionError(f"supplement {supplement_id} not placed")
