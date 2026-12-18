from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.feedback import FeedbackOut, FeedbackUpdate
from app.services import feedback_service, interview_mapper, interview_service, pdf_export
from app.services.interview_access import require_owner, require_read_access

router = APIRouter(
    prefix="/interviews/{interview_id}/feedback",
    tags=["feedback"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=FeedbackOut)
def get_feedback(
    interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> FeedbackOut:
    interview = interview_service.get_detail(db, interview_id)
    require_read_access(interview, user)
    return feedback_service.get_feedback(db, interview_id)


@router.put("", response_model=FeedbackOut)
def save_feedback(
    interview_id: int,
    data: FeedbackUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> FeedbackOut:
    interview = interview_service.get_detail(db, interview_id)
    require_owner(interview, user)
    return feedback_service.save_feedback(db, interview_id, data)


@router.get("/pdf")
def get_feedback_pdf(
    interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Response:
    interview = interview_service.get_detail(db, interview_id)
    require_read_access(interview, user)
    feedback = feedback_service.get_feedback(db, interview_id)
    if feedback.overall_rating is None:
        raise ConflictError("The feedback report must be saved as final before export.")
    interview_out = interview_mapper.to_out(db, interview)
    pdf_bytes = pdf_export.render_feedback_pdf(interview_out, feedback)
    return Response(content=pdf_bytes, media_type="application/pdf")
