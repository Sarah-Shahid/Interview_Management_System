from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.errors import InvalidStatusError, NotFoundError
from app.models.interview import Interview
from app.models.user import User
from app.repositories import candidate_repository, interview_repository
from app.schemas.interview import InterviewCreate, InterviewUpdate
from app.services import feedback_service
from app.services.interview_access import require_owner
from app.services.interview_mapper import tags_to_str


def get_detail(db: Session, interview_id: int) -> Interview:
    interview = interview_repository.get_by_id(db, interview_id)
    if interview is None:
        raise NotFoundError("Interview not found.")
    return interview


def create_interview(db: Session, data: InterviewCreate, user: User) -> Interview:
    if candidate_repository.get_by_id(db, data.candidate_id) is None:
        raise NotFoundError("Candidate not found.")

    interview = Interview(
        candidate_id=data.candidate_id,
        interviewer_id=user.id,
        role=data.role,
        tech_stacks=tags_to_str(data.tech_stacks),
        length_minutes=data.length_minutes,
        status="Scheduled",
    )
    interview_repository.create(db, interview)
    db.commit()
    return interview


def update_interview(
    db: Session, interview: Interview, data: InterviewUpdate, user: User
) -> Interview:
    require_owner(interview, user)
    if interview.status != "Scheduled":
        raise InvalidStatusError("The interview can only be edited while Scheduled.")
    if data.role is not None:
        interview.role = data.role
    if data.tech_stacks is not None:
        interview.tech_stacks = tags_to_str(data.tech_stacks)
    if data.length_minutes is not None:
        interview.length_minutes = data.length_minutes
    db.commit()
    return interview


def start_interview(db: Session, interview: Interview, user: User) -> Interview:
    require_owner(interview, user)
    if interview.status != "Scheduled":
        raise InvalidStatusError("Only a Scheduled interview can be started.")
    if not interview.questions:
        raise InvalidStatusError("Add at least one question before starting.")
    interview.status = "In Progress"
    interview.start_time = datetime.now(UTC)
    db.commit()
    return interview


def end_interview(db: Session, interview: Interview, user: User) -> Interview:
    require_owner(interview, user)
    if interview.status != "In Progress":
        raise InvalidStatusError("Only an In Progress interview can be ended.")
    interview.status = "Completed"
    interview.end_time = datetime.now(UTC)
    feedback_service.build_draft(db, interview)
    db.commit()
    return interview


def cancel_interview(db: Session, interview: Interview, user: User) -> Interview:
    require_owner(interview, user)
    if interview.status != "Scheduled":
        raise InvalidStatusError("Only a Scheduled interview can be cancelled.")
    interview.status = "Cancelled"
    db.commit()
    return interview
