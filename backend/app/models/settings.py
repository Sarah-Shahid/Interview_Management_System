from sqlalchemy import Boolean, CheckConstraint, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Settings(Base):
    __tablename__ = "settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_settings_single"),
        CheckConstraint("freshness_window_days >= 0", name="ck_settings_window"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    skill_weight: Mapped[float] = mapped_column(Numeric(5, 4, asdecimal=False), nullable=False)
    difficulty_weight: Mapped[float] = mapped_column(
        Numeric(5, 4, asdecimal=False), nullable=False
    )
    freshness_weight: Mapped[float] = mapped_column(
        Numeric(5, 4, asdecimal=False), nullable=False
    )
    freshness_window_days: Mapped[int] = mapped_column(nullable=False)
    ai_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
