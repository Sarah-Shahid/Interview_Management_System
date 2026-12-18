from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, NotFoundError
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.user import User
from app.repositories import candidate_repository
from app.schemas.candidate import (
    CandidateCreate,
    CandidateOut,
    CandidateSummaryOut,
    CandidateUpdate,
)


def _interviews_for(db: Session, candidate_id: int) -> list[Interview]:
    return list(
        db.scalars(select(Interview).where(Interview.candidate_id == candidate_id)).all()
    )


def _can_see_details(db: Session, candidate_id: int, user: User) -> bool:
    if user.role == "Admin":
        return True
    interviews = _interviews_for(db, candidate_id)
    if not interviews:
        return True
    return any(i.interviewer_id == user.id for i in interviews)


def list_candidates(
    db: Session, search: str | None, page: int, page_size: int
) -> tuple[list[CandidateSummaryOut], int]:
    items, total = candidate_repository.list_candidates(db, search, page, page_size)
    return [CandidateSummaryOut.model_validate(c) for c in items], total


def get_candidate_detail(
    db: Session, candidate_id: int, user: User
) -> tuple[CandidateOut, list[Interview]]:
    candidate = candidate_repository.get_by_id(db, candidate_id)
    if candidate is None:
        raise NotFoundError("Candidate not found.")
    visible = _can_see_details(db, candidate_id, user)
    out = CandidateOut(
        id=candidate.id,
        name=candidate.name,
        yoe=candidate.yoe,
        notes=candidate.notes if visible else None,
        resume_text=candidate.resume_text if visible else None,
    )
    all_interviews = _interviews_for(db, candidate_id)
    if user.role == "Admin":
        visible_interviews = all_interviews
    else:
        visible_interviews = [i for i in all_interviews if i.interviewer_id == user.id]
    return out, visible_interviews


def create_candidate(db: Session, data: CandidateCreate) -> Candidate:
    candidate = Candidate(
        name=data.name, yoe=data.yoe, notes=data.notes, resume_text=data.resume_text
    )
    candidate_repository.create(db, candidate)
    db.commit()
    return candidate


def update_candidate(
    db: Session, candidate_id: int, data: CandidateUpdate, user: User
) -> Candidate:
    candidate = candidate_repository.get_by_id(db, candidate_id)
    if candidate is None:
        raise NotFoundError("Candidate not found.")
    if not _can_see_details(db, candidate_id, user):
        raise ForbiddenError("You cannot edit this candidate.")
    if data.name is not None:
        candidate.name = data.name
    if data.yoe is not None:
        candidate.yoe = data.yoe
    if data.notes is not None:
        candidate.notes = data.notes
    if data.resume_text is not None:
        candidate.resume_text = data.resume_text
    db.commit()
    return candidate
