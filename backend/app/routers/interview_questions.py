from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.interview import AddQuestionRequest, ReorderRequest, ReplacementRequest
from app.schemas.interview_question import InterviewQuestionOut, InterviewQuestionUpdate
from app.services import interview_mapper, interview_question_service, interview_service

router = APIRouter(
    prefix="/interviews/{interview_id}/questions",
    tags=["interview-questions"],
    dependencies=[Depends(get_current_user)],
)


@router.post("", response_model=InterviewQuestionOut, status_code=201)
def add_question(
    interview_id: int,
    data: AddQuestionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> InterviewQuestionOut:
    interview = interview_service.get_detail(db, interview_id)
    iq = interview_question_service.add_question(db, interview, data, user)
    return interview_mapper.iq_to_out(db, iq)


@router.patch("/{iq_id}", response_model=InterviewQuestionOut)
def update_question(
    interview_id: int,
    iq_id: int,
    data: InterviewQuestionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> InterviewQuestionOut:
    interview = interview_service.get_detail(db, interview_id)
    iq = interview_question_service.update_entry(db, interview, iq_id, data, user)
    return interview_mapper.iq_to_out(db, iq)


@router.put("/{iq_id}/replacement", response_model=InterviewQuestionOut)
def replace_question(
    interview_id: int,
    iq_id: int,
    data: ReplacementRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> InterviewQuestionOut:
    interview = interview_service.get_detail(db, interview_id)
    iq = interview_question_service.replace_question(db, interview, iq_id, data, user)
    return interview_mapper.iq_to_out(db, iq)


@router.delete("/{iq_id}", status_code=204)
def remove_question(
    interview_id: int,
    iq_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    interview = interview_service.get_detail(db, interview_id)
    interview_question_service.remove_question(db, interview, iq_id, user)


@router.put("/order")
def reorder_questions(
    interview_id: int,
    data: ReorderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    interview = interview_service.get_detail(db, interview_id)
    interview_question_service.reorder_questions(db, interview, data, user)
    return interview_mapper.to_detail_out(db, interview)
