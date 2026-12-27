# Phase 2: feedback and settings (Umayrah)

## Problem in the Phase 1 design
- `feedback.skill_ratings` held a JSON object, and `strengths` and `gaps` held one value per line.
- `settings.score_weights` held three values as JSON.

These columns are not atomic, so the tables were not in 1NF. `01_schema.sql` fixes this.

## Relational schema
- feedback(**id**, interview_id FK UNIQUE, overall_rating, final_text, ai_assisted)
- feedback_skill_ratings(**feedback_id** FK, **skill**, rating)
- feedback_points(**feedback_id** FK, **point_type**, **position**, point_text)
- settings(**id**, freshness_window_days, ai_enabled, skill_weight, difficulty_weight, freshness_weight)

## Functional dependencies and BCNF
A table is in BCNF when the left side of every non-trivial dependency is a superkey.

| Table | Functional dependencies | Candidate keys | BCNF because |
|---|---|---|---|
| feedback | id -> all columns; interview_id -> all columns | id, interview_id | both left sides are keys |
| feedback_skill_ratings | (feedback_id, skill) -> rating | (feedback_id, skill) | the left side is the key |
| feedback_points | (feedback_id, point_type, position) -> point_text | (feedback_id, point_type, position) | the left side is the key |
| settings | id -> all other columns | id | the left side is the key |

- `final_text` is a free-text report that is read and edited as one value, so it is atomic.
- The three weights must sum to 1. This is a CHECK constraint. `settings` has one row,
  so it causes no repeated data.

## Check constraints
overall_rating 1 to 5; skill rating 1 to 5; point_type Strength or Gap; position above 0;
each weight 0 to 1 and their sum 1; freshness window 0 or more; settings id is 1.
