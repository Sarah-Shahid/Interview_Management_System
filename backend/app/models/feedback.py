from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.interview import Interview


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("overall_rating BETWEEN 1 AND 5", name="ck_feedback_rating"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    interview_id: Mapped[int] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    overall_rating: Mapped[int | None] = mapped_column()
    final_text: Mapped[str | None] = mapped_column(Text)
    ai_assisted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    interview: Mapped["Interview"] = relationship(back_populates="feedback")
    skills: Mapped[list["FeedbackSkillRating"]] = relationship(cascade="all, delete-orphan")
    points: Mapped[list["FeedbackPoint"]] = relationship(
        cascade="all, delete-orphan", order_by="FeedbackPoint.position"
    )


class FeedbackSkillRating(Base):
    __tablename__ = "feedback_skill_ratings"

    feedback_id: Mapped[int] = mapped_column(
        ForeignKey("feedback.id", ondelete="CASCADE"), primary_key=True
    )
    skill: Mapped[str] = mapped_column(String(50), primary_key=True)
    rating: Mapped[float] = mapped_column(Numeric(3, 2, asdecimal=False), nullable=False)


class FeedbackPoint(Base):
    __tablename__ = "feedback_points"

    feedback_id: Mapped[int] = mapped_column(
        ForeignKey("feedback.id", ondelete="CASCADE"), primary_key=True
    )
    point_type: Mapped[str] = mapped_column(String(10), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    point_text: Mapped[str] = mapped_column(String(500), nullable=False)
