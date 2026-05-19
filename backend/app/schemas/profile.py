"""사용자 프로필 스키마."""

from datetime import time

from pydantic import BaseModel, Field


class ProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    breakfast_time: time | None = None
    lunch_time: time | None = None
    dinner_time: time | None = None
    bedtime: time | None = None
    stomach_sensitivity: str | None = Field(
        default=None, pattern="^(normal|sensitive|very_sensitive)$"
    )


class ProfileResponse(BaseModel):
    display_name: str | None
    breakfast_time: time
    lunch_time: time
    dinner_time: time
    bedtime: time
    stomach_sensitivity: str
    timezone: str

    model_config = {"from_attributes": True}


class OnboardingState(BaseModel):
    profile_set: bool
    supplements_count: int
    schedule_generated: bool
