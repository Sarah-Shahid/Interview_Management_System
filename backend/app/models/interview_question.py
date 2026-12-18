from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import IQ_STATUSES
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.interview import Interview
    from app.models.question import Question


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"
    __table_args__ = (
        UniqueConstraint("interview_id", "order_no", name="uq_interview_order"),
        CheckConstraint(
            "(question_id IS NULL) != (adhoc_text IS NULL)", name="ck_iq_source"
        ),
        CheckConstraint(f"status IN {IQ_STATUSES}", name="ck_iq_status"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_iq_rating"),
        CheckConstraint("rating IS NULL OR status = 'Asked'", name="ck_iq_rating_asked"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    interview_id: Mapped[int] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[int | None] = mapped_column(ForeignKey("questions.id"))
    adhoc_text: Mapped[str | None] = mapped_column(Text)
    order_no: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="Pending")
    rating: Mapped[int | None] = mapped_column()
    notes: Mapped[str | None] = mapped_column(Text)

    interview: Mapped["Interview"] = relationship(back_populates="questions")
    question: Mapped["Question | None"] = relationship()
