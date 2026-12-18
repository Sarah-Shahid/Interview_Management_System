from sqlalchemy.orm import Session

from app.core.constants import IQ_STATUSES
from app.core.errors import ConflictError, InvalidStatusError, NotFoundError
from app.models.interview import Interview
from app.models.interview_question import InterviewQuestion
from app.models.user import User
from app.repositories import interview_question_repository, question_repository
from app.schemas.interview import AddQuestionRequest, ReorderRequest, ReplacementRequest
from app.schemas.interview_question import InterviewQuestionUpdate
from app.services.interview_access import require_owner


def _require_editable(interview: Interview) -> None:
    if interview.status != "Scheduled":
        raise InvalidStatusError("The question list can only be edited while Scheduled.")


def add_question(
    db: Session, interview: Interview, data: AddQuestionRequest, user: User
) -> InterviewQuestion:
    require_owner(interview, user)
    if (data.question_id is None) == (data.adhoc_text is None):
        raise ConflictError("Provide exactly one of question_id or adhoc_text.")

    if data.adhoc_text is not None:
        if interview.status not in ("Scheduled", "In Progress"):
            raise InvalidStatusError(
                "Ad-hoc questions can be added while Scheduled or In Progress."
            )
    else:
        _require_editable(interview)
        if question_repository.get_by_id(db, data.question_id) is None:
            raise NotFoundError("Question not found.")
        if any(iq.question_id == data.question_id for iq in interview.questions):
            raise ConflictError("This question is already on the list.")

    order_no = interview_question_repository.next_order_no(db, interview.id)
    iq = InterviewQuestion(
        interview_id=interview.id,
        question_id=data.question_id,
        adhoc_text=data.adhoc_text,
        order_no=order_no,
        status="Pending",
    )
    interview_question_repository.add(db, iq)
    db.commit()
    return iq


def replace_question(
    db: Session, interview: Interview, iq_id: int, data: ReplacementRequest, user: User
) -> InterviewQuestion:
    require_owner(interview, user)
    _require_editable(interview)
    iq = interview_question_repository.get(db, interview.id, iq_id)
    if iq is None:
        raise NotFoundError("Interview question not found.")
    if question_repository.get_by_id(db, data.question_id) is None:
        raise NotFoundError("Question not found.")
    if any(
        other.question_id == data.question_id for other in interview.questions if other.id != iq_id
    ):
        raise ConflictError("This question is already on the list.")

    iq.question_id = data.question_id
    iq.adhoc_text = None
    iq.status = "Pending"
    iq.rating = None
    iq.notes = None
    db.commit()
    return iq


def remove_question(db: Session, interview: Interview, iq_id: int, user: User) -> None:
    require_owner(interview, user)
    _require_editable(interview)
    iq = interview_question_repository.get(db, interview.id, iq_id)
    if iq is None:
        raise NotFoundError("Interview question not found.")
    interview_question_repository.delete(db, iq)
    remaining = [q for q in interview.questions if q.id != iq_id]
    interview_question_repository.renumber(db, interview.id, [q.id for q in remaining])
    db.commit()


def reorder_questions(
    db: Session, interview: Interview, data: ReorderRequest, user: User
) -> None:
    require_owner(interview, user)
    _require_editable(interview)
    current_ids = {iq.id for iq in interview.questions}
    if set(data.ids) != current_ids or len(data.ids) != len(current_ids):
        raise ConflictError("The id list must contain every question exactly once.")
    interview_question_repository.renumber(db, interview.id, data.ids)
    db.commit()


def update_entry(
    db: Session, interview: Interview, iq_id: int, data: InterviewQuestionUpdate, user: User
) -> InterviewQuestion:
    require_owner(interview, user)
    if interview.status != "In Progress":
        raise InvalidStatusError("Live-session changes require In Progress status.")
    iq = interview_question_repository.get(db, interview.id, iq_id)
    if iq is None:
        raise NotFoundError("Interview question not found.")

    new_status = data.status if data.status is not None else iq.status
    if new_status not in IQ_STATUSES:
        raise ConflictError(f"status must be one of {IQ_STATUSES}")
    if data.rating is not None and new_status != "Asked":
        raise ConflictError("A rating is only allowed when status is Asked.")

    iq.status = new_status
    if new_status != "Asked":
        iq.rating = None
    elif data.rating is not None:
        iq.rating = data.rating
    if data.notes is not None:
        iq.notes = data.notes

    db.commit()
    return iq
