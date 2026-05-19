"""시간표 / 상호작용 분석 라우트."""

from datetime import datetime, time

from fastapi import APIRouter
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DbSession
from app.models.ingredient import Ingredient, IngredientInteraction
from app.models.product import Product, ProductIngredient
from app.models.schedule import ScheduleRun, ScheduleSlotItem
from app.models.user_supplement import UserSupplement, UserSupplementIngredient
from app.schemas.schedule import (
    InteractionAnalysisItem,
    InteractionAnalysisResponse,
    ScheduleItem,
    ScheduleResponse,
    ScheduleSlot,
    ScheduleSummary,
    ScheduleWarning,
)
from app.services.schedule_engine import (
    ALGORITHM_VERSION,
    IngredientRef,
    InteractionRule,
    ProfileInput,
    SupplementInput,
    place_supplements,
)

router = APIRouter()


def _load_rules(db) -> list[InteractionRule]:
    rows = db.scalars(
        select(IngredientInteraction).options(
            selectinload(IngredientInteraction.ingredient_a),
            selectinload(IngredientInteraction.ingredient_b),
        )
    ).all()
    rules: list[InteractionRule] = []
    for r in rows:
        rules.append(
            InteractionRule(
                external_id=r.external_id,
                type=r.type,
                severity=r.severity,
                hours_apart=r.hours_apart,
                advice_ko=r.advice_ko,
                source=r.source,
                ingredient_a=r.ingredient_a.slug,
                ingredient_b=r.ingredient_b.slug if r.ingredient_b else None,
                applies_to_extra=r.applies_to_extra,
            )
        )
    return rules


def _build_supplement_inputs(db, user_id: int) -> list[SupplementInput]:
    supps = db.scalars(
        select(UserSupplement)
        .where(UserSupplement.user_id == user_id)
        .where(UserSupplement.archived.is_(False))
        .options(
            selectinload(UserSupplement.product)
            .selectinload(Product.ingredients)
            .selectinload(ProductIngredient.product),
            selectinload(UserSupplement.direct_ingredients).selectinload(
                UserSupplementIngredient.ingredient
            ),
        )
    ).all()

    result: list[SupplementInput] = []
    for s in supps:
        display = s.product.name if s.product else (s.custom_name or "이름 없음")
        ings: list[IngredientRef] = []
        if s.product:
            for pi in s.product.ingredients:
                ing = db.get(Ingredient, pi.ingredient_id)
                if ing is None:
                    continue
                ings.append(
                    IngredientRef(
                        slug=ing.slug,
                        name_ko=ing.name_ko,
                        category=ing.category,
                        default_slot=ing.default_slot,
                        fat_soluble=ing.fat_soluble,
                    )
                )
        else:
            for usi in s.direct_ingredients:
                ing = usi.ingredient
                ings.append(
                    IngredientRef(
                        slug=ing.slug,
                        name_ko=ing.name_ko,
                        category=ing.category,
                        default_slot=ing.default_slot,
                        fat_soluble=ing.fat_soluble,
                    )
                )
        if not ings:
            continue
        result.append(
            SupplementInput(
                id=s.id,
                display_name=display,
                doses_per_day=s.doses_per_day,
                preferred_timing=s.preferred_timing,
                ingredients=ings,
            )
        )
    return result


def _profile_input(user) -> ProfileInput:
    p = user.profile
    return ProfileInput(
        breakfast_time=p.breakfast_time,
        lunch_time=p.lunch_time,
        dinner_time=p.dinner_time,
        bedtime=p.bedtime,
        stomach_sensitivity=p.stomach_sensitivity,
    )


def _run_and_save(db, user_id: int, user) -> ScheduleResponse:
    profile = _profile_input(user)
    supps = _build_supplement_inputs(db, user_id)
    rules = _load_rules(db)
    result = place_supplements(profile, supps, rules)

    # 기존 current run 폐기
    db.execute(
        update(ScheduleRun)
        .where(ScheduleRun.user_id == user_id)
        .where(ScheduleRun.is_current.is_(True))
        .values(is_current=False)
    )
    run = ScheduleRun(
        user_id=user_id,
        algorithm_version=ALGORITHM_VERSION,
        inputs_snapshot={
            "supplements": [
                {
                    "id": s.id,
                    "display_name": s.display_name,
                    "doses_per_day": s.doses_per_day,
                    "ingredients": [i.slug for i in s.ingredients],
                }
                for s in supps
            ],
            "profile": {
                "breakfast_time": profile.breakfast_time.strftime("%H:%M"),
                "lunch_time": profile.lunch_time.strftime("%H:%M"),
                "dinner_time": profile.dinner_time.strftime("%H:%M"),
                "bedtime": profile.bedtime.strftime("%H:%M"),
                "stomach_sensitivity": profile.stomach_sensitivity,
            },
        },
        conflicts_count=result.conflicts,
        warnings_count=result.warnings,
        is_current=True,
    )
    db.add(run)
    db.flush()

    response_slots: list[ScheduleSlot] = []
    for order_idx, bucket in enumerate(result.slots):
        items: list[ScheduleItem] = []
        for item_idx, dose in enumerate(bucket.items):
            db_item = ScheduleSlotItem(
                schedule_run_id=run.id,
                slot_key=bucket.key,
                slot_order=item_idx,
                user_supplement_id=dose.supplement_id,
                dose_sequence=dose.sequence,
                warnings=dose.warnings,
            )
            db.add(db_item)
            db.flush()
            items.append(
                ScheduleItem(
                    id=db_item.id,
                    user_supplement_id=dose.supplement_id,
                    display_name=dose.display_name,
                    ingredient_summary=[i.name_ko for i in dose.ingredients],
                    dose_sequence=dose.sequence,
                    warnings=[
                        ScheduleWarning(
                            interaction_id=w.get("interaction_id", "_"),
                            severity=w.get("severity", "info"),
                            advice_ko=w.get("advice_ko", ""),
                            source=w.get("source", ""),
                        )
                        for w in dose.warnings
                    ],
                )
            )
        response_slots.append(
            ScheduleSlot(
                key=bucket.key, label=bucket.label, time=bucket.time_str, items=items
            )
        )

    db.commit()
    return ScheduleResponse(
        run_id=run.id,
        generated_at=run.generated_at,
        algorithm_version=ALGORITHM_VERSION,
        slots=response_slots,
        summary=ScheduleSummary(
            total_doses=result.total_doses,
            conflicts=result.conflicts,
            warnings=result.warnings,
        ),
    )


@router.get("/schedule/current", response_model=ScheduleResponse)
def get_current_schedule(user: CurrentUser, db: DbSession) -> ScheduleResponse:
    return _run_and_save(db, user.id, user)


@router.post("/schedule/regenerate", response_model=ScheduleResponse)
def regenerate(user: CurrentUser, db: DbSession) -> ScheduleResponse:
    return _run_and_save(db, user.id, user)


@router.get("/interactions", response_model=InteractionAnalysisResponse)
def my_interactions(user: CurrentUser, db: DbSession) -> InteractionAnalysisResponse:
    """내 영양제 기준 상호작용 분석."""
    supps = _build_supplement_inputs(db, user.id)
    rules = _load_rules(db)

    # 사용자가 가진 ingredient slug 집합
    user_slugs: set[str] = set()
    supp_map: dict[str, list[dict]] = {}  # slug -> [{id, name}]
    for s in supps:
        for ing in s.ingredients:
            user_slugs.add(ing.slug)
            supp_map.setdefault(ing.slug, []).append(
                {"id": s.id, "name": s.display_name}
            )

    items: list[InteractionAnalysisItem] = []
    counts = {"info": 0, "warning": 0, "danger": 0}
    seen_ids: set[str] = set()

    for r in rules:
        if r.external_id in seen_ids:
            continue
        slugs_a = {r.ingredient_a, *(r.applies_to_extra or [])}
        if r.ingredient_b is None:
            # 단일 가이드. user가 가진 성분이면 표시
            if not (slugs_a & user_slugs):
                continue
        else:
            # 양쪽 다 user에 있어야 (외부 _caffeine 등은 항상 있는 것으로 간주)
            b_present = r.ingredient_b.startswith("_") or r.ingredient_b in user_slugs
            a_present = bool(slugs_a & user_slugs)
            if not (a_present and b_present):
                continue

        a_match = next(iter(slugs_a & user_slugs), r.ingredient_a)
        ing_a = next(s for s in supps[0].ingredients if False) if False else None
        # 한글명 조회
        a_name = db.scalar(
            select(Ingredient.name_ko).where(Ingredient.slug == a_match)
        ) or a_match
        b_name = None
        if r.ingredient_b:
            b_name = db.scalar(
                select(Ingredient.name_ko).where(Ingredient.slug == r.ingredient_b)
            ) or r.ingredient_b

        affected: list[dict] = []
        for slug in slugs_a:
            for entry in supp_map.get(slug, []):
                if entry not in affected:
                    affected.append(entry)
        if r.ingredient_b and not r.ingredient_b.startswith("_"):
            for entry in supp_map.get(r.ingredient_b, []):
                if entry not in affected:
                    affected.append(entry)

        items.append(
            InteractionAnalysisItem(
                interaction_id=r.external_id,
                type=r.type,
                severity=r.severity,
                hours_apart=r.hours_apart,
                ingredient_a_slug=a_match,
                ingredient_a_name=a_name,
                ingredient_b_slug=r.ingredient_b,
                ingredient_b_name=b_name,
                advice_ko=r.advice_ko,
                source=r.source,
                affected_supplements=affected,
            )
        )
        counts[r.severity] = counts.get(r.severity, 0) + 1
        seen_ids.add(r.external_id)

    return InteractionAnalysisResponse(items=items, summary=counts)
