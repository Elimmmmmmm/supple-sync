"""UserSupplement / UserSupplementIngredient 모델."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.ingredient import Ingredient
    from app.models.product import Product
    from app.models.user import User


class UserSupplement(Base):
    __tablename__ = "user_supplements"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("products.id")
    )
    custom_name: Mapped[str | None] = mapped_column(String(120))
    doses_per_day: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    preferred_timing: Mapped[str | None] = mapped_column(String(20))
    notes: Mapped[str | None] = mapped_column(Text)
    archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped["User"] = relationship("User", back_populates="supplements")
    product: Mapped["Product | None"] = relationship("Product")
    direct_ingredients: Mapped[list["UserSupplementIngredient"]] = relationship(
        "UserSupplementIngredient",
        back_populates="supplement",
        cascade="all, delete-orphan",
    )


class UserSupplementIngredient(Base):
    """사용자가 product 없이 직접 입력한 영양제의 성분."""

    __tablename__ = "user_supplement_ingredients"
    __table_args__ = (
        UniqueConstraint(
            "user_supplement_id", "ingredient_id", name="uq_user_supp_ingredient"
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_supplement_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("user_supplements.id", ondelete="CASCADE"),
        nullable=False,
    )
    ingredient_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("ingredients.id"), nullable=False
    )
    amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    unit: Mapped[str | None] = mapped_column(String(20))

    supplement: Mapped["UserSupplement"] = relationship(
        "UserSupplement", back_populates="direct_ingredients"
    )
    ingredient: Mapped["Ingredient"] = relationship("Ingredient")
