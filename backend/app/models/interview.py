from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import INTERVIEW_STATUSES
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.feedback import Feedback
    from app.models.interview_question import InterviewQuestion


class InterviewSkill(Base):
    __tablename__ = "interview_skills"
    __table_args__ = (
        UniqueConstraint("interview_id", "tech_stack_tag", name="uq_interview_tag"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    interview_id: Mapped[int] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False
    )
    tech_stack_tag: Mapped[str] = mapped_column(String(50), nullable=False)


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
    length_minutes: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Scheduled")
    start_time: Mapped[datetime | None] = mapped_column()
    end_time: Mapped[datetime | None] = mapped_column()

    skills: Mapped[list[InterviewSkill]] = relationship(
        cascade="all, delete-orphan", order_by=InterviewSkill.id, lazy="selectin"
    )
    questions: Mapped[list["InterviewQuestion"]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )
    feedback: Mapped["Feedback | None"] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )

    @property
    def tech_stacks(self) -> list[str]:
        return [s.tech_stack_tag for s in self.skills]

    def set_tech_stacks(self, tags: list[str]) -> None:
        old = {s.tech_stack_tag.lower(): s for s in self.skills}
        new = {t.strip().lower(): t.strip() for t in tags if t.strip()}
        self.skills = [old.get(k) or InterviewSkill(tech_stack_tag=v) for k, v in new.items()]