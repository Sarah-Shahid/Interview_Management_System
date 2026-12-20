from datetime import UTC, datetime, timedelta

import pytest

from app.engine.recommendation import CandidateQuestion, generate_recommendation

NOW = datetime(2026, 1, 1, tzinfo=UTC)
WEIGHTS = {"skill": 0.5, "difficulty": 0.3, "freshness": 0.2}
STAGES = ["Warm-up", "Core Technical", "Problem Solving", "Wrap-up"]


def q(id, category="Core Technical", difficulty="Medium", tags=(), minutes=1,
      min_yoe=None, max_yoe=None, last_used_at=None):
    return CandidateQuestion(
        id=id,
        category=category,
        difficulty=difficulty,
        min_yoe=min_yoe,
        max_yoe=max_yoe,
        estimated_minutes=minutes,
        tags=list(tags),
        last_used_at=last_used_at,
    )


# ---------- YOE band decides the target difficulty ----------


@pytest.mark.parametrize(
    "yoe, best_id",
    [
        (0, 1),  # Junior -> Easy
        (1, 1),  # last Junior value
        (2, 2),  # first Mid value -> Medium
        (5, 2),  # last Mid value
        (6, 3),  # first Senior value -> Hard
        (20, 3),
    ],
)
def test_candidate_experience_picks_the_best_fitting_difficulty(yoe, best_id):
    questions = [q(1, difficulty="Easy"), q(2, difficulty="Medium"), q(3, difficulty="Hard")]
    outcome = generate_recommendation(yoe, [], 100, WEIGHTS, 30, questions, NOW)
    assert max(outcome.scores, key=outcome.scores.get) == best_id


def test_one_level_off_scores_between_a_perfect_and_a_two_level_miss():
    questions = [q(1, difficulty="Easy"), q(2, difficulty="Medium"), q(3, difficulty="Hard")]
    scores = generate_recommendation(1, [], 100, WEIGHTS, 30, questions, NOW).scores  # Junior
    assert scores[1] > scores[2] > scores[3]


# ---------- weights ----------


def test_difficulty_only_weights_prefer_the_matching_difficulty():
    weights = {"skill": 0.0, "difficulty": 1.0, "freshness": 0.0}
    questions = [q(1, difficulty="Easy"), q(2, difficulty="Hard", tags=["Python"])]
    scores = generate_recommendation(1, ["Python"], 100, weights, 30, questions, NOW).scores
    assert scores[1] == 1.0
    assert scores[2] == 0.0


def test_skill_only_weights_prefer_the_better_tag_match():
    weights = {"skill": 1.0, "difficulty": 0.0, "freshness": 0.0}
    questions = [q(1, difficulty="Easy"), q(2, difficulty="Hard", tags=["Python"])]
    scores = generate_recommendation(1, ["Python"], 100, weights, 30, questions, NOW).scores
    assert scores[1] == 0.5  # generic question
    assert scores[2] == 1.0  # every tag matches


# ---------- eligibility edge cases ----------


@pytest.mark.parametrize("yoe, kept", [(2, False), (3, True), (4, False)])
def test_yoe_range_is_inclusive_on_both_ends(yoe, kept):
    outcome = generate_recommendation(
        yoe, [], 100, WEIGHTS, 30, [q(1, min_yoe=3, max_yoe=3)], NOW
    )
    assert (1 in outcome.selected_ids) is kept


def test_tag_matching_ignores_case():
    outcome = generate_recommendation(3, ["PYTHON"], 100, WEIGHTS, 30, [q(1, tags=["python"])], NOW)
    assert outcome.selected_ids == [1]


def test_question_with_no_yoe_limits_suits_every_candidate():
    outcome = generate_recommendation(40, [], 100, WEIGHTS, 30, [q(1)], NOW)
    assert outcome.selected_ids == [1]


# ---------- freshness ----------


def test_question_used_exactly_one_window_ago_is_fully_fresh_again():
    old = q(1, last_used_at=NOW - timedelta(days=30))
    never = q(2)
    scores = generate_recommendation(3, [], 100, WEIGHTS, 30, [old, never], NOW).scores
    assert scores[1] == scores[2]


def test_a_freshness_window_of_zero_ignores_recent_use():
    recent = q(1, last_used_at=NOW - timedelta(days=1))
    never = q(2)
    scores = generate_recommendation(3, [], 100, WEIGHTS, 0, [recent, never], NOW).scores
    assert scores[1] == scores[2]


def test_recently_used_question_ranks_below_a_fresh_one():
    used_yesterday = q(1, last_used_at=NOW - timedelta(days=1))
    never_used = q(2)
    scores = generate_recommendation(3, [], 100, WEIGHTS, 30, [used_yesterday, never_used], NOW).scores
    assert scores[1] < scores[2]


# ---------- stage order and time budget ----------


def test_selected_questions_follow_the_stage_order():
    questions = [
        q(1, category="Wrap-up"),
        q(2, category="Problem Solving"),
        q(3, category="Core Technical"),
        q(4, category="Warm-up"),
    ]
    outcome = generate_recommendation(3, [], 100, WEIGHTS, 30, questions, NOW)
    assert outcome.selected_ids == [4, 3, 2, 1]


def test_higher_scoring_question_is_picked_first_within_a_stage():
    weak = q(1, difficulty="Hard")  # two levels off for a Mid candidate
    strong = q(2, difficulty="Medium")
    outcome = generate_recommendation(3, [], 100, WEIGHTS, 30, [weak, strong], NOW)
    assert outcome.selected_ids == [2, 1]


@pytest.mark.parametrize("length", [15, 30, 45, 60, 90])
def test_total_time_never_exceeds_the_interview_length(length):
    questions = [
        q(i, category=STAGES[i % 4], minutes=3 + (i % 7), difficulty=["Easy", "Medium", "Hard"][i % 3])
        for i in range(1, 41)
    ]
    outcome = generate_recommendation(3, [], length, WEIGHTS, 30, questions, NOW)
    assert outcome.total_minutes <= length
    assert outcome.total_minutes == sum(
        next(x.estimated_minutes for x in questions if x.id == i) for i in outcome.selected_ids
    )


def test_an_empty_question_bank_reports_a_shortage():
    outcome = generate_recommendation(3, ["Python"], 60, WEIGHTS, 30, [], NOW)
    assert outcome.selected_ids == []
    assert outcome.total_minutes == 0
    assert outcome.shortage is True


def test_no_shortage_when_the_bank_fills_the_whole_interview():
    questions = [
        q(1, category="Warm-up", minutes=10),
        q(2, category="Core Technical", minutes=50),
        q(3, category="Problem Solving", minutes=30),
        q(4, category="Wrap-up", minutes=10),
    ]
    outcome = generate_recommendation(3, [], 100, WEIGHTS, 30, questions, NOW)
    assert outcome.total_minutes == 100
    assert outcome.shortage is False


def test_same_input_always_gives_the_same_output():
    questions = [q(i, category=STAGES[i % 4], minutes=4) for i in range(1, 15)]
    first = generate_recommendation(3, [], 60, WEIGHTS, 30, questions, NOW)
    second = generate_recommendation(3, [], 60, WEIGHTS, 30, list(reversed(questions)), NOW)
    assert first.selected_ids == second.selected_ids
    assert first.scores == second.scores