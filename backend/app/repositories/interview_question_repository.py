from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.interview_question import InterviewQuestion


def get(db: Session, interview_id: int, iq_id: int) -> InterviewQuestion | None:
    return db.scalar(
        select(InterviewQuestion).where(
            InterviewQuestion.id == iq_id, InterviewQuestion.interview_id == interview_id
        )
    )


def list_for_interview(db: Session, interview_id: int) -> list[InterviewQuestion]:
    return list(
        db.scalars(
            select(InterviewQuestion)
            .where(InterviewQuestion.interview_id == interview_id)
            .order_by(InterviewQuestion.order_no)
        ).all()
    )


def next_order_no(db: Session, interview_id: int) -> int:
    current_max = db.scalar(
        select(func.max(InterviewQuestion.order_no)).where(
            InterviewQuestion.interview_id == interview_id
        )
    )
    return (current_max or 0) + 1


def has_question(db: Session, interview_id: int, question_id: int) -> bool:
    return (
        db.scalar(
            select(InterviewQuestion.id).where(
                InterviewQuestion.interview_id == interview_id,
                InterviewQuestion.question_id == question_id,
            )
        )
        is not None
    )


def add(db: Session, iq: InterviewQuestion) -> InterviewQuestion:
    db.add(iq)
    db.flush()
    return iq


def renumber(db: Session, interview_id: int, ordered_ids: list[int]) -> None:
    """Move every row to a negative order first, then assign final numbers,
    so the (interview_id, order_no) unique constraint is never violated mid-update."""
    rows = {iq.id: iq for iq in list_for_interview(db, interview_id)}
    for position, iq_id in enumerate(ordered_ids, start=1):
        rows[iq_id].order_no = -position
    db.flush()
    for position, iq_id in enumerate(ordered_ids, start=1):
        rows[iq_id].order_no = position
    db.flush()


def delete(db: Session, iq: InterviewQuestion) -> None:
    db.delete(iq)
    db.flush()
