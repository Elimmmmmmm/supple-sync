"""
시간표 자동 배치 엔진 v1.0.

04_api_db_spec.md 4-4 의사코드 구현.

핵심 흐름:
1. UserSupplement → dose 단위로 펼침
2. 각 dose의 1차 슬롯 결정 (도미넌트 성분 default_slot 기준)
3. 같은 슬롯 내 충돌 감지 → severity별 처리 (분리 / 경고 / 시너지)
4. 분할 복용(doses_per_day≥2) 분배
5. 위장 민감도 보정
6. 사용자 명시 선호 반영
7. 외부 요인(카페인/알코올) 경고 부착
8. SlotBucket 결과 반환

DB 의존성을 최소화하기 위해 입력을 dataclass로 받음. 라우터에서 모델→dataclass 변환.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time, timedelta
from typing import Literal

ALGORITHM_VERSION = "v1.0.0"

# 슬롯 키 상수
SLOT_MORNING_FASTING = "morning_fasting"
SLOT_MORNING_WITH_MEAL = "morning_with_meal"
SLOT_LUNCH_WITH_MEAL = "lunch_with_meal"
SLOT_DINNER_WITH_MEAL = "dinner_with_meal"
SLOT_BEDTIME = "bedtime"

SLOT_LABELS: dict[str, str] = {
    SLOT_MORNING_FASTING: "아침 공복",
    SLOT_MORNING_WITH_MEAL: "아침 식후",
    SLOT_LUNCH_WITH_MEAL: "점심 식후",
    SLOT_DINNER_WITH_MEAL: "저녁 식후",
    SLOT_BEDTIME: "취침 전",
}

SLOT_ORDER: list[str] = [
    SLOT_MORNING_FASTING,
    SLOT_MORNING_WITH_MEAL,
    SLOT_LUNCH_WITH_MEAL,
    SLOT_DINNER_WITH_MEAL,
    SLOT_BEDTIME,
]

# 도미넌트 성분 우선순위 (높을수록 시간 제약이 강함)
INGREDIENT_PRIORITY: dict[str, int] = {
    "melatonin": 100,
    "iron": 90,
    "magnesium": 80,
    "calcium": 70,
    "probiotics": 65,
    "vit_d": 60,
    "vit_a": 60,
    "vit_e": 60,
    "vit_k": 60,
    "omega3": 55,
    "coq10": 50,
    "lutein": 50,
    "zinc": 45,
    "selenium": 40,
    "copper": 35,
    "vit_b12": 30,
    "vit_b9": 30,
    "vit_b6": 30,
    "vit_b1": 25,
    "vit_b2": 25,
    "vit_b3": 25,
    "biotin": 25,
    "vit_c": 20,
    "ginseng": 20,
    "ashwagandha": 20,
    "curcumin": 15,
    "ginkgo": 15,
    "garlic_ext": 15,
    "milk_thistle": 15,
    "st_johns_wort": 15,
    "collagen": 10,
}


# ----- 입력 데이터클래스 -----


@dataclass
class IngredientRef:
    slug: str
    name_ko: str
    category: str
    default_slot: str
    fat_soluble: bool = False


@dataclass
class SupplementInput:
    """엔진 입력용. UserSupplement 모델을 평탄화한 형태."""

    id: int
    display_name: str
    doses_per_day: int
    preferred_timing: str | None  # with_meal|fasting|auto|None
    ingredients: list[IngredientRef]


@dataclass
class InteractionRule:
    external_id: str
    type: str
    severity: Literal["info", "warning", "danger"]
    hours_apart: int | None
    advice_ko: str
    source: str
    ingredient_a: str  # slug
    ingredient_b: str | None  # slug (None이면 단일 성분 규칙)
    applies_to_extra: list[str] | None = None  # 추가 적용 slug 목록


@dataclass
class ProfileInput:
    breakfast_time: time
    lunch_time: time
    dinner_time: time
    bedtime: time
    stomach_sensitivity: str = "normal"  # normal|sensitive|very_sensitive


# ----- 내부 작업 객체 -----


@dataclass
class Dose:
    supplement_id: int
    display_name: str
    sequence: int
    ingredients: list[IngredientRef]
    preferred_timing: str | None
    slot_key: str = ""
    warnings: list[dict] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.supplement_id}#{self.sequence}"

    def dominant(self) -> IngredientRef:
        return max(
            self.ingredients,
            key=lambda i: INGREDIENT_PRIORITY.get(i.slug, 10),
        )


@dataclass
class SlotBucket:
    key: str
    label: str
    time_str: str
    items: list[Dose] = field(default_factory=list)


@dataclass
class ScheduleResult:
    slots: list[SlotBucket]
    total_doses: int
    conflicts: int
    warnings: int
    algorithm_version: str = ALGORITHM_VERSION


# ----- 보조 유틸 -----


def _shift_time(t: time, minutes: int) -> time:
    """주어진 time을 분 단위로 시프트. 일자 경계는 같은 분만 적용."""
    total = (t.hour * 60 + t.minute + minutes) % (24 * 60)
    if total < 0:
        total += 24 * 60
    return time(hour=total // 60, minute=total % 60)


def compute_slot_times(profile: ProfileInput) -> dict[str, str]:
    return {
        SLOT_MORNING_FASTING: _shift_time(profile.breakfast_time, -30).strftime("%H:%M"),
        SLOT_MORNING_WITH_MEAL: _shift_time(profile.breakfast_time, 30).strftime("%H:%M"),
        SLOT_LUNCH_WITH_MEAL: _shift_time(profile.lunch_time, 30).strftime("%H:%M"),
        SLOT_DINNER_WITH_MEAL: _shift_time(profile.dinner_time, 30).strftime("%H:%M"),
        SLOT_BEDTIME: _shift_time(profile.bedtime, -30).strftime("%H:%M"),
    }


def _decide_default_slot(dose: Dose) -> str:
    """도미넌트 성분 또는 사용자 선호를 기반으로 1차 슬롯 결정."""
    if dose.preferred_timing == "with_meal":
        return SLOT_MORNING_WITH_MEAL
    if dose.preferred_timing == "fasting":
        return SLOT_MORNING_FASTING

    dominant = dose.dominant()
    ds = dominant.default_slot

    # split_morning_evening 처리
    if ds == "split_morning_evening":
        return SLOT_MORNING_WITH_MEAL if dose.sequence == 1 else SLOT_DINNER_WITH_MEAL

    # 단일 단어 슬롯 → 표준 슬롯 매핑
    mapping = {
        "morning_fasting": SLOT_MORNING_FASTING,
        "morning_with_meal": SLOT_MORNING_WITH_MEAL,
        "evening_with_meal": SLOT_DINNER_WITH_MEAL,
        "bedtime": SLOT_BEDTIME,
    }
    return mapping.get(ds, SLOT_MORNING_WITH_MEAL)


def _build_interaction_index(
    rules: list[InteractionRule],
) -> dict[tuple[str, str], InteractionRule]:
    """slug 쌍 → 규칙. 단방향+양방향 키 모두 등록."""
    idx: dict[tuple[str, str], InteractionRule] = {}
    for r in rules:
        if r.ingredient_b is None:
            continue
        idx[(r.ingredient_a, r.ingredient_b)] = r
        idx[(r.ingredient_b, r.ingredient_a)] = r
        for extra in r.applies_to_extra or []:
            if extra != r.ingredient_a:
                idx[(extra, r.ingredient_b)] = r
                idx[(r.ingredient_b, extra)] = r
    return idx


def _single_ingredient_rules_by_slug(
    rules: list[InteractionRule],
) -> dict[str, list[InteractionRule]]:
    """단일 성분 가이드 (b가 None) 인덱스."""
    by_slug: dict[str, list[InteractionRule]] = {}
    for r in rules:
        if r.ingredient_b is not None:
            continue
        by_slug.setdefault(r.ingredient_a, []).append(r)
        for extra in r.applies_to_extra or []:
            by_slug.setdefault(extra, []).append(r)
    return by_slug


def _adjacent_slot(slot_key: str) -> str:
    """slot에서 가장 가까운 다음 슬롯."""
    idx = SLOT_ORDER.index(slot_key)
    if idx + 1 < len(SLOT_ORDER):
        return SLOT_ORDER[idx + 1]
    # 끝이면 한 칸 앞
    return SLOT_ORDER[max(0, idx - 1)]


# ----- 메인 엔진 -----


def place_supplements(
    profile: ProfileInput,
    supplements: list[SupplementInput],
    rules: list[InteractionRule],
) -> ScheduleResult:
    """전체 알고리즘 실행."""
    if not supplements:
        return _empty_result(profile)

    # STEP 1: 영양제 → dose 펼치기
    doses: list[Dose] = []
    for s in supplements:
        for seq in range(1, s.doses_per_day + 1):
            doses.append(
                Dose(
                    supplement_id=s.id,
                    display_name=s.display_name,
                    sequence=seq,
                    ingredients=s.ingredients,
                    preferred_timing=s.preferred_timing,
                )
            )

    # STEP 2: 1차 슬롯 후보 결정
    for d in doses:
        d.slot_key = _decide_default_slot(d)

    # STEP 3-4: 분할 복용 분배 (이미 STEP 2의 split_morning_evening이 처리)
    # 추가: doses_per_day == 3 케이스
    by_supp: dict[int, list[Dose]] = {}
    for d in doses:
        by_supp.setdefault(d.supplement_id, []).append(d)
    for ds in by_supp.values():
        if len(ds) == 3:
            ds[0].slot_key = SLOT_MORNING_WITH_MEAL
            ds[1].slot_key = SLOT_LUNCH_WITH_MEAL
            ds[2].slot_key = SLOT_DINNER_WITH_MEAL

    # STEP 5: 위장 민감도 보정
    if profile.stomach_sensitivity in ("sensitive", "very_sensitive"):
        for d in doses:
            if d.slot_key != SLOT_MORNING_FASTING:
                continue
            dom = d.dominant()
            # 유산균은 공복 유지
            if dom.slug == "probiotics":
                continue
            # 매우 민감: 철분까지 식후로 (대신 경고)
            if profile.stomach_sensitivity == "very_sensitive" and dom.slug == "iron":
                d.slot_key = SLOT_MORNING_WITH_MEAL
                d.warnings.append(
                    {
                        "type": "stomach_sensitivity_iron",
                        "severity": "info",
                        "advice_ko": "위장 보호를 위해 식후로 이동. 흡수율 일부 감소 가능.",
                        "source": "위장 민감도 자동 보정",
                    }
                )
            elif dom.slug != "iron":
                d.slot_key = SLOT_MORNING_WITH_MEAL

    # STEP 6: 사용자 명시 선호 재확인 (STEP 5 이후 다시)
    for d in doses:
        if d.preferred_timing == "with_meal" and d.slot_key == SLOT_MORNING_FASTING:
            d.slot_key = SLOT_MORNING_WITH_MEAL
        elif d.preferred_timing == "fasting" and d.slot_key != SLOT_MORNING_FASTING:
            # 사용자 명시 공복 선호. 위장 민감 경고와 함께 강제 이동
            if profile.stomach_sensitivity == "very_sensitive":
                d.warnings.append(
                    {
                        "type": "user_pref_vs_sensitivity",
                        "severity": "info",
                        "advice_ko": "공복 선호 설정. 위장 민감도와 충돌 가능.",
                        "source": "사용자 선호",
                    }
                )
            d.slot_key = SLOT_MORNING_FASTING

    # STEP 3': 슬롯 내 충돌 감지 + 해결
    pair_index = _build_interaction_index(rules)
    single_index = _single_ingredient_rules_by_slug(rules)
    conflicts_count = 0

    # 슬롯별 도즈 그룹화
    def doses_in(slot_key: str) -> list[Dose]:
        return [d for d in doses if d.slot_key == slot_key]

    for slot_key in SLOT_ORDER:
        items = doses_in(slot_key)
        if len(items) < 2:
            continue

        # 같은 슬롯의 모든 (dose_i, dose_j) 페어 검사
        moved = False
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                d_i, d_j = items[i], items[j]
                for ing_a in d_i.ingredients:
                    for ing_b in d_j.ingredients:
                        rule = pair_index.get((ing_a.slug, ing_b.slug))
                        if rule is None:
                            continue
                        if rule.type == "synergy":
                            # info 카드만 부착
                            _attach_warning(d_i, rule)
                            _attach_warning(d_j, rule)
                        elif rule.type in ("separate_hours", "caution"):
                            if rule.severity == "warning":
                                # 더 우선순위 낮은 도즈를 인접 슬롯으로 이동
                                target = _pick_movable(d_i, d_j)
                                target.slot_key = _adjacent_slot(slot_key)
                                _attach_warning(d_i, rule)
                                _attach_warning(d_j, rule)
                                moved = True
                                conflicts_count += 1
                            else:
                                _attach_warning(d_i, rule)
                                _attach_warning(d_j, rule)
                        elif rule.type == "contraindicated":
                            # 자동 이동 X, 명시적 위험 표시
                            _attach_warning(d_i, rule)
                            _attach_warning(d_j, rule)
                            conflicts_count += 1
        # 이동이 일어났다면 한 번 더 보정 안 함 (단순화: O(1)회 충돌 해소)
        _ = moved

    # STEP 7: 외부 요인 / 단일 성분 가이드 경고 부착
    for d in doses:
        seen_ext_ids: set[str] = set()
        for ing in d.ingredients:
            for r in single_index.get(ing.slug, []):
                if r.external_id in seen_ext_ids:
                    continue
                _attach_warning(d, r)
                seen_ext_ids.add(r.external_id)
            # 카페인/알코올 등 외부 상호작용
            for ext_slug in ("_caffeine", "_alcohol"):
                rule = pair_index.get((ing.slug, ext_slug))
                if rule and rule.external_id not in seen_ext_ids:
                    _attach_warning(d, rule)
                    seen_ext_ids.add(rule.external_id)

    # STEP 8: SlotBucket 만들기
    slot_times = compute_slot_times(profile)
    buckets: list[SlotBucket] = []
    for slot_key in SLOT_ORDER:
        items = doses_in(slot_key)
        # 점심 슬롯은 비어있으면 표시 안 함
        if slot_key == SLOT_LUNCH_WITH_MEAL and not items:
            continue
        buckets.append(
            SlotBucket(
                key=slot_key,
                label=SLOT_LABELS[slot_key],
                time_str=slot_times[slot_key],
                items=items,
            )
        )

    warnings_count = sum(
        1 for d in doses for w in d.warnings if w.get("severity") in ("warning", "danger")
    )

    return ScheduleResult(
        slots=buckets,
        total_doses=len(doses),
        conflicts=conflicts_count,
        warnings=warnings_count,
    )


def _pick_movable(a: Dose, b: Dose) -> Dose:
    """둘 중 우선순위가 낮은(이동해도 되는) 쪽을 반환."""
    prio_a = INGREDIENT_PRIORITY.get(a.dominant().slug, 10)
    prio_b = INGREDIENT_PRIORITY.get(b.dominant().slug, 10)
    return a if prio_a < prio_b else b


def _attach_warning(d: Dose, rule: InteractionRule) -> None:
    """중복 방지하며 경고 부착."""
    for w in d.warnings:
        if w.get("interaction_id") == rule.external_id:
            return
    d.warnings.append(
        {
            "interaction_id": rule.external_id,
            "type": rule.type,
            "severity": rule.severity,
            "advice_ko": rule.advice_ko,
            "source": rule.source,
        }
    )


def _empty_result(profile: ProfileInput) -> ScheduleResult:
    slot_times = compute_slot_times(profile)
    buckets = [
        SlotBucket(key=k, label=SLOT_LABELS[k], time_str=slot_times[k], items=[])
        for k in SLOT_ORDER
        if k != SLOT_LUNCH_WITH_MEAL
    ]
    return ScheduleResult(slots=buckets, total_doses=0, conflicts=0, warnings=0)
