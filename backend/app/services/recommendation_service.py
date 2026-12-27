from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.errors import InvalidStatusError
from app.engine.recommendation import CandidateQuestion, freshness_score, generate_recommendation
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.interview_question import InterviewQuestion
from app.models.user import User
from app.repositories import (
    interview_question_repository,
    interview_repository,
    question_repository,
    settings_repository,
)
from app.schemas.interview import RecommendationResult
from app.schemas.interview_question import RecommendationReasons
from app.services.interview_access import require_owner
from app.services.interview_mapper import tags_from_str, to_detail_out


def generate_recommendations(
    db: Session, interview: Interview, user: User
) -> RecommendationResult:
    require_owner(interview, user)
    if interview.status != "Scheduled":
        raise InvalidStatusError("Recommendations can only be generated while Scheduled.")

    candidate = db.get(Candidate, interview.candidate_id)
    settings = settings_repository.get(db)
    weights = {
        "skill": settings.skill_weight,
        "difficulty": settings.difficulty_weight,
        "freshness": settings.freshness_weight,
    }
    interview_tags = tags_from_str(interview.tech_stacks)
    interview_tags_lower = {t.lower() for t in interview_tags}
    now = datetime.now(UTC)

    rows = question_repository.list_active_with_last_used(db)
    by_id = {q.id: (q, last_used) for q, last_used in rows}
    candidates = [
        CandidateQuestion(
            id=q.id,
            category=q.category,
            difficulty=q.difficulty,
            min_yoe=q.min_yoe,
            max_yoe=q.max_yoe,
            estimated_minutes=q.estimated_minutes,
            tags=[s.tech_stack_tag for s in q.skills],
            last_used_at=last_used,
        )
        for q, last_used in rows
    ]
    outcome = generate_recommendation(
        candidate_yoe=candidate.yoe,
        interview_tags=interview_tags,
        length_minutes=interview.length_minutes,
        score_weights=weights,
        freshness_window_days=settings.freshness_window_days,
        questions=candidates,
        now=now,
    )

    for existing in list(interview.questions):
        db.delete(existing)
    db.flush()

    scores_by_iq: dict[int, float] = {}
    for order_no, question_id in enumerate(outcome.selected_ids, start=1):
        iq = InterviewQuestion(
            interview_id=interview.id,
            question_id=question_id,
            order_no=order_no,
            status="Pending",
        )
        interview_question_repository.add(db, iq)
        scores_by_iq[iq.id] = outcome.scores[question_id]
    db.commit()

    detail = to_detail_out(db, interview_repository.get_by_id(db, interview.id))
    for out_q in detail.questions:
        if out_q.question_id is not None and out_q.question_id in by_id:
            q, last_used = by_id[out_q.question_id]
            q_tags = [s.tech_stack_tag for s in q.skills]
            matched = [t for t in q_tags if t.lower() in interview_tags_lower]
            out_q.reasons = RecommendationReasons(
                matched_tags=matched,
                difficulty=q.difficulty,
                estimated_minutes=q.estimated_minutes,
                freshness=freshness_score(last_used, settings.freshness_window_days, now),
            )
    return RecommendationResult(interview=detail, scores=scores_by_iq, shortage=outcome.shortage)
