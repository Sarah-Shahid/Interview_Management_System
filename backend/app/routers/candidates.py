from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.candidate import (
    CandidateCreate,
    CandidateOut,
    CandidateSummaryOut,
    CandidateUpdate,
)
from app.schemas.common import Page
from app.schemas.interview import InterviewOut
from app.services import candidate_service, interview_mapper

router = APIRouter(
    prefix="/candidates", tags=["candidates"], dependencies=[Depends(get_current_user)]
)


@router.get("", response_model=Page[CandidateSummaryOut])
def list_candidates(
    search: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> Page[CandidateSummaryOut]:
    items, total = candidate_service.list_candidates(db, search, page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=CandidateOut, status_code=201)
def create_candidate(data: CandidateCreate, db: Session = Depends(get_db)) -> CandidateOut:
    candidate = candidate_service.create_candidate(db, data)
    return CandidateOut.model_validate(candidate)


class CandidateDetailOut(CandidateOut):
    interviews: list[InterviewOut]


@router.get("/{candidate_id}", response_model=CandidateDetailOut)
def get_candidate(
    candidate_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> CandidateDetailOut:
    candidate, interviews = candidate_service.get_candidate_detail(db, candidate_id, user)
    return CandidateDetailOut(
        **candidate.model_dump(),
        interviews=[interview_mapper.to_out(db, i) for i in interviews],
    )


@router.patch("/{candidate_id}", response_model=CandidateOut)
def update_candidate(
    candidate_id: int,
    data: CandidateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> CandidateOut:
    candidate = candidate_service.update_candidate(db, candidate_id, data, user)
    return CandidateOut.model_validate(candidate)
