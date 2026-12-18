from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.repositories import interview_repository
from app.schemas.common import Page
from app.schemas.interview import (
    InterviewCreate,
    InterviewDetailOut,
    InterviewOut,
    InterviewUpdate,
    RecommendationResult,
)
from app.services import interview_mapper, interview_service, recommendation_service
from app.services.interview_access import require_read_access

router = APIRouter(
    prefix="/interviews", tags=["interviews"], dependencies=[Depends(get_current_user)]
)


@router.get("", response_model=Page[InterviewOut])
def list_interviews(
    status: str | None = None,
    candidate_id: int | None = None,
    interviewer_id: int | None = None,
    from_: date | None = Query(None, alias="from"),
    to: date | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Page[InterviewOut]:
    if user.role != "Admin":
        interviewer_id = user.id
    items, total = interview_repository.list_interviews(
        db, status, candidate_id, interviewer_id, from_, to, page, page_size
    )
    return Page(
        items=[interview_mapper.to_out(db, i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=InterviewDetailOut, status_code=201)
def create_interview(
    data: InterviewCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> InterviewDetailOut:
    interview = interview_service.create_interview(db, data, user)
    return interview_mapper.to_detail_out(db, interview)


@router.get("/{interview_id}", response_model=InterviewDetailOut)
def get_interview(
    interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> InterviewDetailOut:
    interview = interview_service.get_detail(db, interview_id)
    require_read_access(interview, user)
    return interview_mapper.to_detail_out(db, interview)


@router.patch("/{interview_id}", response_model=InterviewDetailOut)
def update_interview(
    interview_id: int,
    data: InterviewUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> InterviewDetailOut:
    interview = interview_service.get_detail(db, interview_id)
    interview_service.update_interview(db, interview, data, user)
    return interview_mapper.to_detail_out(db, interview)


@router.post("/{interview_id}/recommendations", response_model=RecommendationResult)
def recommend(
    interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> RecommendationResult:
    interview = interview_service.get_detail(db, interview_id)
    return recommendation_service.generate_recommendations(db, interview, user)


@router.post("/{interview_id}/start", response_model=InterviewDetailOut)
def start_interview(
    interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> InterviewDetailOut:
    interview = interview_service.get_detail(db, interview_id)
    interview_service.start_interview(db, interview, user)
    return interview_mapper.to_detail_out(db, interview)


@router.post("/{interview_id}/end", response_model=InterviewDetailOut)
def end_interview(
    interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> InterviewDetailOut:
    interview = interview_service.get_detail(db, interview_id)
    interview_service.end_interview(db, interview, user)
    return interview_mapper.to_detail_out(db, interview)


@router.post("/{interview_id}/cancel", response_model=InterviewDetailOut)
def cancel_interview(
    interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> InterviewDetailOut:
    interview = interview_service.get_detail(db, interview_id)
    interview_service.cancel_interview(db, interview, user)
    return interview_mapper.to_detail_out(db, interview)
