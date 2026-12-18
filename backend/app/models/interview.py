from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import INTERVIEW_STATUSES
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.feedback import Feedback
    from app.models.interview_question import InterviewQuestion


class Interview(Base):
    __tablename__ = "interviews"
    __table_args__ = (
        CheckConstraint("length_minutes > 0", name="ck_interviews_length"),
        CheckConstraint(f"status IN {INTERVIEW_STATUSES}", name="ck_interviews_status"),
        CheckConstraint(
            "end_time IS NULL OR (start_time IS NOT NULL AND end_time >= start_time)",
            name="ck_interviews_times",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id"), nullable=False)
    interviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(100), nullable=False)
    tech_stacks: Mapped[str | None] = mapped_column(String(500))
    length_minutes: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Scheduled")
    start_time: Mapped[datetime | None] = mapped_column()
    end_time: Mapped[datetime | None] = mapped_column()

    questions: Mapped[list["InterviewQuestion"]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )
    feedback: Mapped["Feedback | None"] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )
