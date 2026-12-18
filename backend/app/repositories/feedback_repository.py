from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.feedback import Feedback


def get_by_interview(db: Session, interview_id: int) -> Feedback | None:
    return db.scalar(select(Feedback).where(Feedback.interview_id == interview_id))


def create(db: Session, feedback: Feedback) -> Feedback:
    db.add(feedback)
    db.flush()
    return feedback
