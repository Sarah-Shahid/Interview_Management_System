"""Pure recommendation engine. See SCHEMA.md section 3.2.

No database access, no network, no clock: every input is passed in so the
logic stays testable and swappable (NFR-12).
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from app.core.constants import (
    BAND_TARGET_DIFFICULTY,
    DIFFICULTY_LEVEL,
    STAGE_ORDER,
    STAGE_PERCENT,
    YOE_BAND_JUNIOR_MAX,
    YOE_BAND_MID_MAX,
)


@dataclass
class CandidateQuestion:
    id: int
    category: str
    difficulty: str
    min_yoe: int | None
    max_yoe: int | None
    estimated_minutes: int
    tags: list[str]
    last_used_at: datetime | None


@dataclass
class RecommendationOutcome:
    selected_ids: list[int]
    scores: dict[int, float]
    total_minutes: int
    shortage: bool


def _yoe_band(yoe: int) -> str:
    if yoe < YOE_BAND_JUNIOR_MAX:
        return "Junior"
    if yoe <= YOE_BAND_MID_MAX:
        return "Mid"
    return "Senior"


def _skill_match(question_tags: list[str], interview_tags_lower: set[str]) -> float:
    if not question_tags:
        return 0.5
    matched = sum(1 for t in question_tags if t.lower() in interview_tags_lower)
    return matched / len(question_tags)


def _difficulty_fit(difficulty: str, target: str) -> float:
    diff = abs(DIFFICULTY_LEVEL[difficulty] - DIFFICULTY_LEVEL[target])
    return {0: 1.0, 1: 0.5, 2: 0.0}[diff]


def freshness_score(last_used_at: datetime | None, window_days: int, now: datetime) -> float:
    if last_used_at is None or window_days == 0:
        return 1.0
    if last_used_at.tzinfo is None:  # MySQL DATETIME comes back without a timezone
        last_used_at = last_used_at.replace(tzinfo=UTC)
    days_since = (now - last_used_at).days
    if days_since >= window_days:
        return 1.0
    return days_since / window_days


def generate_recommendation(
    candidate_yoe: int,
    interview_tags: list[str],
    length_minutes: int,
    score_weights: dict[str, float],
    freshness_window_days: int,
    questions: list[CandidateQuestion],
    now: datetime,
) -> RecommendationOutcome:
    interview_tags_lower = {t.lower() for t in interview_tags}
    target_difficulty = BAND_TARGET_DIFFICULTY[_yoe_band(candidate_yoe)]

    eligible: list[CandidateQuestion] = []
    for q in questions:
        q_tags_lower = {t.lower() for t in q.tags}
        if q_tags_lower and not (q_tags_lower & interview_tags_lower):
            continue
        if q.min_yoe is not None and candidate_yoe < q.min_yoe:
            continue
        if q.max_yoe is not None and candidate_yoe > q.max_yoe:
            continue
        eligible.append(q)

    scores: dict[int, float] = {}
    for q in eligible:
        skill = _skill_match(q.tags, interview_tags_lower)
        difficulty_fit = _difficulty_fit(q.difficulty, target_difficulty)
        freshness = freshness_score(q.last_used_at, freshness_window_days, now)
        score = (
            score_weights["skill"] * skill
            + score_weights["difficulty"] * difficulty_fit
            + score_weights["freshness"] * freshness
        )
        scores[q.id] = round(score, 4)

    by_stage: dict[str, list[CandidateQuestion]] = {stage: [] for stage in STAGE_ORDER}
    for q in eligible:
        by_stage[q.category].append(q)

    selected_ids: list[int] = []
    total_minutes = 0
    carry = 0
    any_stage_short = False

    for stage in STAGE_ORDER:
        candidates = sorted(by_stage[stage], key=lambda q: (-scores[q.id], q.id))
        budget = length_minutes * STAGE_PERCENT[stage] + carry
        picked = 0
        for q in candidates:
            cost = q.estimated_minutes * 100
            if cost <= budget:
                selected_ids.append(q.id)
                total_minutes += q.estimated_minutes
                budget -= cost
                picked += 1
        if picked == len(candidates) and budget > 0:
            any_stage_short = True
        carry = budget

    shortage = total_minutes < length_minutes and any_stage_short

    return RecommendationOutcome(
        selected_ids=selected_ids,
        scores=scores,
        total_minutes=total_minutes,
        shortage=shortage,
    )
