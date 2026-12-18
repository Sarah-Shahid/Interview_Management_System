import json
from collections import defaultdict

from sqlalchemy.orm import Session

from app.core.constants import GAP_THRESHOLD, STRENGTH_THRESHOLD
from app.core.errors import NotFoundError
from app.models.feedback import Feedback
from app.models.interview import Interview
from app.repositories import feedback_repository, question_repository
from app.schemas.feedback import FeedbackOut, FeedbackUpdate


def _skill_averages(db: Session, interview: Interview) -> dict[str, float]:
    sums: dict[str, list[int]] = defaultdict(list)
    for iq in interview.questions:
        if iq.status != "Asked" or iq.rating is None:
            continue
        tags: list[str] = []
        if iq.question_id is not None:
            question = question_repository.get_by_id(db, iq.question_id)
            if question is not None:
                tags = [s.tech_stack_tag for s in question.skills]
        for key in tags or ["General"]:
            sums[key].append(iq.rating)
    return {skill: sum(ratings) / len(ratings) for skill, ratings in sums.items()}


def _template_text(db: Session, interview: Interview, averages: dict[str, float]) -> str:
    lines = ["Skill ratings:"]
    for skill, avg in averages.items():
        lines.append(f"- {skill}: {round(avg, 2)}")
    lines.append("")
    lines.append("Notes by question:")
    for iq in sorted(interview.questions, key=lambda q: q.order_no):
        if iq.status != "Asked":
            continue
        label = iq.adhoc_text
        if label is None and iq.question_id is not None:
            question = question_repository.get_by_id(db, iq.question_id)
            label = question.text if question else f"Question #{iq.question_id}"
        rating = iq.rating if iq.rating is not None else "-"
        notes = iq.notes or "(no notes)"
        lines.append(f"- {label}: rated {rating}/5 - {notes}")
    return "\n".join(lines)


def build_draft(db: Session, interview: Interview) -> Feedback:
    averages = _skill_averages(db, interview)
    strengths = [s for s, a in averages.items() if a >= STRENGTH_THRESHOLD]
    gaps = [s for s, a in averages.items() if a < GAP_THRESHOLD]
    feedback = Feedback(
        interview_id=interview.id,
        skill_ratings=json.dumps({s: round(a, 2) for s, a in averages.items()}),
        strengths="\n".join(strengths),
        gaps="\n".join(gaps),
        overall_rating=None,
        final_text=_template_text(db, interview, averages),
        ai_assisted=False,
    )
    return feedback_repository.create(db, feedback)


def _to_out(feedback: Feedback) -> FeedbackOut:
    return FeedbackOut(
        id=feedback.id,
        interview_id=feedback.interview_id,
        skill_ratings=json.loads(feedback.skill_ratings or "{}"),
        strengths=[s for s in (feedback.strengths or "").splitlines() if s],
        gaps=[g for g in (feedback.gaps or "").splitlines() if g],
        overall_rating=feedback.overall_rating,
        final_text=feedback.final_text,
        ai_assisted=feedback.ai_assisted,
    )


def get_feedback(db: Session, interview_id: int) -> FeedbackOut:
    feedback = feedback_repository.get_by_interview(db, interview_id)
    if feedback is None:
        raise NotFoundError("Feedback has not been generated for this interview yet.")
    return _to_out(feedback)


def save_feedback(db: Session, interview_id: int, data: FeedbackUpdate) -> FeedbackOut:
    feedback = feedback_repository.get_by_interview(db, interview_id)
    if feedback is None:
        raise NotFoundError("Feedback has not been generated for this interview yet.")
    feedback.strengths = "\n".join(data.strengths)
    feedback.gaps = "\n".join(data.gaps)
    feedback.overall_rating = data.overall_rating
    feedback.final_text = data.final_text
    feedback.ai_assisted = data.ai_assisted
    db.commit()
    return _to_out(feedback)
