from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import QUESTION_CATEGORIES, QUESTION_DIFFICULTIES
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.question_skill import QuestionSkill


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint(f"category IN {QUESTION_CATEGORIES}", name="ck_questions_category"),
        CheckConstraint(f"difficulty IN {QUESTION_DIFFICULTIES}", name="ck_questions_difficulty"),
        CheckConstraint("min_yoe <= max_yoe", name="ck_questions_yoe"),
        CheckConstraint("estimated_minutes > 0", name="ck_questions_minutes"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False)
    min_yoe: Mapped[int | None] = mapped_column()
    max_yoe: Mapped[int | None] = mapped_column()
    expected_points: Mapped[str | None] = mapped_column(Text)
    follow_ups: Mapped[str | None] = mapped_column(Text)
    estimated_minutes: Mapped[int] = mapped_column(nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)

    skills: Mapped[list["QuestionSkill"]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )
