from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.question import Question


class QuestionSkill(Base):
    __tablename__ = "question_skills"
    __table_args__ = (UniqueConstraint("question_id", "tech_stack_tag", name="uq_question_tag"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    tech_stack_tag: Mapped[str] = mapped_column(String(50), nullable=False)

    question: Mapped["Question"] = relationship(back_populates="skills")
