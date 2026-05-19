"""시간표 응답 스키마."""

from datetime import datetime

from pydantic import BaseModel


class ScheduleWarning(BaseModel):
    interaction_id: str
    severity: str
    advice_ko: str
    source: str


class ScheduleItem(BaseModel):
    id: int
    user_supplement_id: int
    display_name: str
    ingredient_summary: list[str]
    dose_sequence: int
    warnings: list[ScheduleWarning]
    taken_at: datetime | None = None


class ScheduleSlot(BaseModel):
    key: str
    label: str
    time: str
    items: list[ScheduleItem]


class ScheduleSummary(BaseModel):
    total_doses: int
    conflicts: int
    warnings: int


class ScheduleResponse(BaseModel):
    run_id: int
    generated_at: datetime
    algorithm_version: str
    slots: list[ScheduleSlot]
    summary: ScheduleSummary


class InteractionAnalysisItem(BaseModel):
    interaction_id: str
    type: str
    severity: str
    hours_apart: int | None
    ingredient_a_slug: str
    ingredient_a_name: str
    ingredient_b_slug: str | None
    ingredient_b_name: str | None
    advice_ko: str
    source: str
    affected_supplements: list[dict[str, int | str]]


class InteractionAnalysisResponse(BaseModel):
    items: list[InteractionAnalysisItem]
    summary: dict[str, int]


class SlotMoveRequest(BaseModel):
    target_slot_key: str
