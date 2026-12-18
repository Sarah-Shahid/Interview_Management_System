from datetime import UTC, datetime, timedelta

from app.engine.recommendation import CandidateQuestion, generate_recommendation

NOW = datetime(2026, 1, 1, tzinfo=UTC)
WEIGHTS = {"skill": 0.5, "difficulty": 0.3, "freshness": 0.2}


def q(id, category, difficulty, tags, minutes=10, min_yoe=None, max_yoe=None, last_used_at=None):
    return CandidateQuestion(
        id=id,
        category=category,
        difficulty=difficulty,
        min_yoe=min_yoe,
        max_yoe=max_yoe,
        estimated_minutes=minutes,
        tags=tags,
        last_used_at=last_used_at,
    )


def test_generic_question_is_always_kept():
    questions = [q(1, "Warm-up", "Easy", [], minutes=1)]
    outcome = generate_recommendation(1, ["Python"], 60, WEIGHTS, 30, questions, NOW)
    assert 1 in outcome.selected_ids


def test_tagged_question_without_matching_stack_is_dropped():
    questions = [q(1, "Warm-up", "Easy", ["Java"])]
    outcome = generate_recommendation(1, ["Python"], 60, WEIGHTS, 30, questions, NOW)
    assert outcome.selected_ids == []


def test_yoe_range_excludes_out_of_band_candidate():
    questions = [q(1, "Warm-up", "Easy", [], min_yoe=5, max_yoe=10)]
    outcome = generate_recommendation(1, [], 60, WEIGHTS, 30, questions, NOW)
    assert outcome.selected_ids == []


def test_skill_match_is_partial_when_only_some_tags_match():
    questions = [q(1, "Core Technical", "Medium", ["Python", "SQL"], minutes=5)]
    outcome = generate_recommendation(3, ["Python"], 60, WEIGHTS, 30, questions, NOW)
    # SkillMatch = 1/2 = 0.5, DifficultyFit (Mid->Medium) = 1, Freshness = 1 (never used)
    expected = round(0.5 * 0.5 + 0.3 * 1.0 + 0.2 * 1.0, 4)
    assert outcome.scores[1] == expected


def test_freshness_drops_inside_window_and_recovers_outside_it():
    recent = q(1, "Warm-up", "Easy", [], minutes=5, last_used_at=NOW - timedelta(days=10))
    stale = q(2, "Warm-up", "Easy", [], minutes=5, last_used_at=NOW - timedelta(days=40))
    outcome = generate_recommendation(1, [], 60, WEIGHTS, 30, [recent, stale], NOW)
    assert outcome.scores[1] < outcome.scores[2]
    assert outcome.scores[2] == round(0.5 * 0.5 + 0.3 * 1.0 + 0.2 * 1.0, 4)


def test_ties_break_by_ascending_id():
    questions = [q(2, "Warm-up", "Easy", [], minutes=1), q(1, "Warm-up", "Easy", [], minutes=1)]
    outcome = generate_recommendation(1, [], 100, WEIGHTS, 30, questions, NOW)
    assert outcome.selected_ids[0] == 1


def test_stage_budget_is_not_exceeded_and_shortage_is_reported():
    # Only one Warm-up question, costing more than the 10% share; nothing else to fill it.
    questions = [q(1, "Warm-up", "Easy", [], minutes=50)]
    outcome = generate_recommendation(1, [], 60, WEIGHTS, 30, questions, NOW)
    assert outcome.selected_ids == []
    assert outcome.total_minutes == 0
    assert outcome.shortage is True


def test_carry_moves_unused_budget_to_the_next_stage():
    # Warm-up (10% of 100 = 10 min) has nothing to pick, so its budget carries
    # into Core Technical (50% = 50 min), letting a 55-minute question fit.
    questions = [q(1, "Core Technical", "Medium", [], minutes=55, min_yoe=0, max_yoe=10)]
    outcome = generate_recommendation(2, [], 100, WEIGHTS, 30, questions, NOW)
    assert outcome.selected_ids == [1]
    assert outcome.total_minutes == 55
