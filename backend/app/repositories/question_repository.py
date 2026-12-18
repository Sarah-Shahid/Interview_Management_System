from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.interview import Interview
from app.models.interview_question import InterviewQuestion
from app.models.question import Question
from app.models.question_skill import QuestionSkill


def _last_used_subquery():
    return (
        select(
            InterviewQuestion.question_id.label("question_id"),
            func.max(Interview.start_time).label("last_used_at"),
        )
        .join(Interview, Interview.id == InterviewQuestion.interview_id)
        .where(InterviewQuestion.status == "Asked", InterviewQuestion.question_id.is_not(None))
        .group_by(InterviewQuestion.question_id)
        .subquery()
    )


def get_by_id(db: Session, question_id: int) -> Question | None:
    return db.scalar(
        select(Question).options(selectinload(Question.skills)).where(Question.id == question_id)
    )


def text_exists(db: Session, text: str) -> bool:
    return db.scalar(select(Question.id).where(Question.text == text)) is not None


def list_questions(
    db: Session,
    search: str | None,
    tag: str | None,
    category: str | None,
    difficulty: str | None,
    yoe: int | None,
    active: bool | None,
    page: int,
    page_size: int,
) -> tuple[list[tuple[Question, datetime | None]], int]:
    last_used = _last_used_subquery()
    stmt = select(Question, last_used.c.last_used_at).outerjoin(
        last_used, last_used.c.question_id == Question.id
    )
    if search:
        stmt = stmt.where(Question.text.ilike(f"%{search}%"))
    if category:
        stmt = stmt.where(Question.category == category)
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)
    if active is not None:
        stmt = stmt.where(Question.active == active)
    if yoe is not None:
        stmt = stmt.where(
            (Question.min_yoe.is_(None)) | (Question.min_yoe <= yoe),
            (Question.max_yoe.is_(None)) | (Question.max_yoe >= yoe),
        )
    if tag:
        stmt = stmt.where(
            Question.id.in_(
                select(QuestionSkill.question_id).where(
                    func.lower(QuestionSkill.tech_stack_tag) == tag.lower()
                )
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    stmt = (
        stmt.options(selectinload(Question.skills))
        .order_by(Question.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = db.execute(stmt).all()
    return [(row[0], row[1]) for row in rows], total


def list_active_with_last_used(db: Session) -> list[tuple[Question, datetime | None]]:
    last_used = _last_used_subquery()
    stmt = (
        select(Question, last_used.c.last_used_at)
        .outerjoin(last_used, last_used.c.question_id == Question.id)
        .options(selectinload(Question.skills))
        .where(Question.active.is_(True))
    )
    rows = db.execute(stmt).all()
    return [(row[0], row[1]) for row in rows]


def create(db: Session, question: Question) -> Question:
    db.add(question)
    db.flush()
    return question
