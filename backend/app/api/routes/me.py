"""내 프로필 / 온보딩 상태."""

from fastapi import APIRouter
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession
from app.models.schedule import ScheduleRun
from app.models.user_supplement import UserSupplement
from app.schemas.auth import UserPublic
from app.schemas.profile import OnboardingState, ProfileResponse, ProfileUpdate

router = APIRouter()


@router.get("", response_model=UserPublic)
def get_me(user: CurrentUser) -> UserPublic:
    return UserPublic.model_validate(user)


@router.get("/profile", response_model=ProfileResponse)
def get_profile(user: CurrentUser) -> ProfileResponse:
    return ProfileResponse.model_validate(user.profile)


@router.patch("/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate, user: CurrentUser, db: DbSession
) -> ProfileResponse:
    profile = user.profile
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return ProfileResponse.model_validate(profile)


@router.get("/onboarding-state", response_model=OnboardingState)
def onboarding_state(user: CurrentUser, db: DbSession) -> OnboardingState:
    profile_set = user.profile is not None
    supplements_count = (
        db.scalar(
            select(UserSupplement)
            .where(UserSupplement.user_id == user.id)
            .where(UserSupplement.archived.is_(False))
            .limit(1)
        )
        is not None
    )
    n_supplements = len(
        db.scalars(
            select(UserSupplement)
            .where(UserSupplement.user_id == user.id)
            .where(UserSupplement.archived.is_(False))
        ).all()
    )
    schedule = db.scalar(
        select(ScheduleRun)
        .where(ScheduleRun.user_id == user.id)
        .where(ScheduleRun.is_current.is_(True))
    )
    return OnboardingState(
        profile_set=profile_set,
        supplements_count=n_supplements,
        schedule_generated=schedule is not None,
    )
