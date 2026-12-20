from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.core.security import get_current_user, require_admin
from app.db.session import get_db
from app.schemas.common import Page
from app.schemas.question import CsvImportResult, QuestionCreate, QuestionOut, QuestionUpdate
from app.services import csv_import, question_service

router = APIRouter(
    prefix="/questions", tags=["questions"], dependencies=[Depends(get_current_user)]
)


@router.get("", response_model=Page[QuestionOut])
def list_questions(
    search: str | None = None,
    tag: str | None = None,
    category: str | None = None,
    difficulty: str | None = None,
    yoe: int | None = None,
    active: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> Page[QuestionOut]:
    items, total = question_service.list_questions(
        db, search, tag, category, difficulty, yoe, active, page, page_size
    )
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=QuestionOut, status_code=201)
def create_question(data: QuestionCreate, db: Session = Depends(get_db)) -> QuestionOut:
    return question_service.create_question(db, data)


@router.get("/{question_id}", response_model=QuestionOut)
def get_question(question_id: int, db: Session = Depends(get_db)) -> QuestionOut:
    return question_service.get_question(db, question_id)


@router.patch("/{question_id}", response_model=QuestionOut, dependencies=[Depends(require_admin)])
def update_question(
    question_id: int, data: QuestionUpdate, db: Session = Depends(get_db)
) -> QuestionOut:
    return question_service.update_question(db, question_id, data)


@router.post(
    "/import", response_model=CsvImportResult, dependencies=[Depends(require_admin)]
)
async def import_questions(
    file: UploadFile = File(...), db: Session = Depends(get_db)
) -> CsvImportResult:
    raw = await file.read()
    try:
        return csv_import.import_csv(db, raw)
    except ValueError as exc:
        raise ConflictError(str(exc)) from exc
