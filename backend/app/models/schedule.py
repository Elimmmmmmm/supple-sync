"""ScheduleRun / ScheduleSlotItem 모델."""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.user_supplement import UserSupplement


class ScheduleRun(Base):
    __tablename__ = "schedule_runs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    algorithm_version: Mapped[str] = mapped_column(String(20), nullable=False)
    inputs_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    conflicts_count: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    warnings_count: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    user: Mapped["User"] = relationship("User", back_populates="schedule_runs")
    items: Mapped[list["ScheduleSlotItem"]] = relationship(
        "ScheduleSlotItem", back_populates="run", cascade="all, delete-orphan"
    )


class ScheduleSlotItem(Base):
    __tablename__ = "schedule_slot_items"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    schedule_run_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("schedule_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    slot_key: Mapped[str] = mapped_column(String(30), nullable=False)
    slot_order: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    user_supplement_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user_supplements.id"), nullable=False
    )
    dose_sequence: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    warnings: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    taken_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    run: Mapped["ScheduleRun"] = relationship("ScheduleRun", back_populates="items")
    supplement: Mapped["UserSupplement"] = relationship("UserSupplement")
