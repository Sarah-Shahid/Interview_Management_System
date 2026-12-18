from datetime import datetime

from sqlalchemy.orm import Session

from app.core.constants import QUESTION_CATEGORIES, QUESTION_DIFFICULTIES
from app.core.errors import ConflictError, NotFoundError
from app.models.question import Question
from app.models.question_skill import QuestionSkill
from app.repositories import question_repository
from app.schemas.question import QuestionCreate, QuestionOut, QuestionUpdate


def question_to_out(question: Question, last_used_at: datetime | None) -> QuestionOut:
    return QuestionOut(
        id=question.id,
        text=question.text,
        category=question.category,
        difficulty=question.difficulty,
        min_yoe=question.min_yoe,
        max_yoe=question.max_yoe,
        expected_points=question.expected_points,
        follow_ups=question.follow_ups,
        estimated_minutes=question.estimated_minutes,
        active=question.active,
        tags=sorted({s.tech_stack_tag for s in question.skills}),
        last_used_at=last_used_at,
    )


def _dedupe_tags(tags: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for tag in tags:
        trimmed = tag.strip()
        if trimmed:
            seen[trimmed.lower()] = trimmed
    return list(seen.values())


def _validate_fields(category: str, difficulty: str, min_yoe: int, max_yoe: int) -> None:
    if category not in QUESTION_CATEGORIES:
        raise ConflictError(f"category must be one of {QUESTION_CATEGORIES}")
    if difficulty not in QUESTION_DIFFICULTIES:
        raise ConflictError(f"difficulty must be one of {QUESTION_DIFFICULTIES}")
    if min_yoe > max_yoe:
        raise ConflictError("min_yoe must not be greater than max_yoe.")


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
) -> tuple[list[QuestionOut], int]:
    rows, total = question_repository.list_questions(
        db, search, tag, category, difficulty, yoe, active, page, page_size
    )
    return [question_to_out(q, last_used) for q, last_used in rows], total


def get_question(db: Session, question_id: int) -> QuestionOut:
    question = question_repository.get_by_id(db, question_id)
    if question is None:
        raise NotFoundError("Question not found.")
    return question_to_out(question, None)


def create_question(db: Session, data: QuestionCreate) -> QuestionOut:
    _validate_fields(data.category, data.difficulty, data.min_yoe, data.max_yoe)
    question = Question(
        text=data.text,
        category=data.category,
        difficulty=data.difficulty,
        min_yoe=data.min_yoe,
        max_yoe=data.max_yoe,
        expected_points=data.expected_points,
        follow_ups=data.follow_ups,
        estimated_minutes=data.estimated_minutes,
        active=True,
    )
    question.skills = [QuestionSkill(tech_stack_tag=t) for t in _dedupe_tags(data.tags)]
    question_repository.create(db, question)
    db.commit()
    return question_to_out(question, None)


def update_question(db: Session, question_id: int, data: QuestionUpdate) -> QuestionOut:
    question = question_repository.get_by_id(db, question_id)
    if question is None:
        raise NotFoundError("Question not found.")

    category = data.category if data.category is not None else question.category
    difficulty = data.difficulty if data.difficulty is not None else question.difficulty
    min_yoe = data.min_yoe if data.min_yoe is not None else question.min_yoe
    max_yoe = data.max_yoe if data.max_yoe is not None else question.max_yoe
    _validate_fields(category, difficulty, min_yoe, max_yoe)

    question.category = category
    question.difficulty = difficulty
    question.min_yoe = min_yoe
    question.max_yoe = max_yoe
    if data.text is not None:
        question.text = data.text
    if data.expected_points is not None:
        question.expected_points = data.expected_points
    if data.follow_ups is not None:
        question.follow_ups = data.follow_ups
    if data.estimated_minutes is not None:
        question.estimated_minutes = data.estimated_minutes
    if data.active is not None:
        question.active = data.active
    if data.tags is not None:
        question.skills = [QuestionSkill(tech_stack_tag=t) for t in _dedupe_tags(data.tags)]

    db.commit()
    return question_to_out(question, None)
