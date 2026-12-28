-- Run once. Screenshot both EXPLAIN outputs.
EXPLAIN SELECT id, interview_id, overall_rating FROM feedback WHERE overall_rating = 5;

CREATE INDEX idx_feedback_overall_rating ON feedback (overall_rating);
ANALYZE TABLE feedback;

EXPLAIN SELECT id, interview_id, overall_rating FROM feedback WHERE overall_rating = 5;
