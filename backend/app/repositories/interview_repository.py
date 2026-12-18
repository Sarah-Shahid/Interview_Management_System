from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.user import User


def get_by_id(db: Session, interview_id: int) -> Interview | None:
    return db.scalar(
        select(Interview)
        .options(selectinload(Interview.questions), selectinload(Interview.feedback))
        .where(Interview.id == interview_id)
    )


def names_for(db: Session, interview: Interview) -> tuple[str, str]:
    candidate = db.get(Candidate, interview.candidate_id)
    interviewer = db.get(User, interview.interviewer_id)
    return (candidate.name if candidate else ""), (interviewer.name if interviewer else "")


def list_interviews(
    db: Session,
    status: str | None,
    candidate_id: int | None,
    interviewer_id: int | None,
    date_from: date | None,
    date_to: date | None,
    page: int,
    page_size: int,
) -> tuple[list[Interview], int]:
    stmt = select(Interview)
    if status:
        stmt = stmt.where(Interview.status == status)
    if candidate_id:
        stmt = stmt.where(Interview.candidate_id == candidate_id)
    if interviewer_id:
        stmt = stmt.where(Interview.interviewer_id == interviewer_id)
    if date_from:
        stmt = stmt.where(Interview.start_time >= date_from)
    if date_to:
        stmt = stmt.where(Interview.start_time <= date_to)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.order_by(Interview.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return list(items), total


def create(db: Session, interview: Interview) -> Interview:
    db.add(interview)
    db.flush()
    return interview
