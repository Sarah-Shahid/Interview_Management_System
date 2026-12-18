from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.candidate import Candidate


def get_by_id(db: Session, candidate_id: int) -> Candidate | None:
    return db.get(Candidate, candidate_id)


def list_candidates(
    db: Session, search: str | None, page: int, page_size: int
) -> tuple[list[Candidate], int]:
    stmt = select(Candidate)
    if search:
        stmt = stmt.where(Candidate.name.ilike(f"%{search}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.order_by(Candidate.id).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return list(items), total


def create(db: Session, candidate: Candidate) -> Candidate:
    db.add(candidate)
    db.flush()
    return candidate
