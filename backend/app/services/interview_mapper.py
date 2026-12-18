from sqlalchemy.orm import Session

from app.models.interview import Interview
from app.models.interview_question import InterviewQuestion
from app.repositories import interview_repository, question_repository
from app.schemas.interview import InterviewDetailOut, InterviewOut
from app.schemas.interview_question import InterviewQuestionOut
from app.schemas.question import QuestionOut
from app.services.question_service import question_to_out


def tags_to_str(tags: list[str]) -> str:
    cleaned = dict.fromkeys(t.strip() for t in tags if t.strip())
    return ",".join(cleaned)


def tags_from_str(value: str | None) -> list[str]:
    return [t for t in (value or "").split(",") if t]


def to_out(db: Session, interview: Interview) -> InterviewOut:
    candidate_name, interviewer_name = interview_repository.names_for(db, interview)
    return InterviewOut(
        id=interview.id,
        candidate_id=interview.candidate_id,
        interviewer_id=interview.interviewer_id,
        role=interview.role,
        tech_stacks=tags_from_str(interview.tech_stacks),
        length_minutes=interview.length_minutes,
        status=interview.status,
        start_time=interview.start_time,
        end_time=interview.end_time,
        candidate_name=candidate_name,
        interviewer_name=interviewer_name,
    )


def iq_to_out(db: Session, iq: InterviewQuestion) -> InterviewQuestionOut:
    question_out: QuestionOut | None = None
    if iq.question_id is not None:
        question = question_repository.get_by_id(db, iq.question_id)
        if question is not None:
            question_out = question_to_out(question, None)
    return InterviewQuestionOut(
        id=iq.id,
        interview_id=iq.interview_id,
        question_id=iq.question_id,
        adhoc_text=iq.adhoc_text,
        order_no=iq.order_no,
        status=iq.status,
        rating=iq.rating,
        notes=iq.notes,
        question=question_out,
    )


def to_detail_out(db: Session, interview: Interview) -> InterviewDetailOut:
    base = to_out(db, interview)
    questions = sorted(interview.questions, key=lambda q: q.order_no)
    out_questions = [iq_to_out(db, iq) for iq in questions]
    total_minutes = sum(
        q.question.estimated_minutes for q in out_questions if q.question is not None
    )
    return InterviewDetailOut(
        **base.model_dump(), questions=out_questions, total_minutes=total_minutes
    )
