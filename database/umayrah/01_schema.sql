CREATE TABLE feedback_skill_ratings (
  feedback_id INT NOT NULL,
  skill VARCHAR(50) NOT NULL,
  rating DECIMAL(3,2) NOT NULL,
  PRIMARY KEY (feedback_id, skill),
  CONSTRAINT fk_fsr_feedback FOREIGN KEY (feedback_id)
    REFERENCES feedback(id) ON DELETE CASCADE,
  CONSTRAINT ck_fsr_rating CHECK (rating BETWEEN 1 AND 5)
);

CREATE TABLE feedback_points (
  feedback_id INT NOT NULL,
  point_type VARCHAR(10) NOT NULL,
  position INT NOT NULL,
  point_text VARCHAR(500) NOT NULL,
  PRIMARY KEY (feedback_id, point_type, position),
  CONSTRAINT fk_fp_feedback FOREIGN KEY (feedback_id)
    REFERENCES feedback(id) ON DELETE CASCADE,
  CONSTRAINT ck_fp_type CHECK (point_type IN ('Strength','Gap')),
  CONSTRAINT ck_fp_position CHECK (position > 0)
);

INSERT INTO feedback_skill_ratings (feedback_id, skill, rating)
SELECT f.id, k.skill, JSON_EXTRACT(f.skill_ratings, CONCAT('$."', k.skill, '"'))
FROM feedback f,
  JSON_TABLE(JSON_KEYS(f.skill_ratings), '$[*]' COLUMNS (skill VARCHAR(50) PATH '$')) k
WHERE f.skill_ratings IS NOT NULL;

INSERT INTO feedback_points (feedback_id, point_type, position, point_text)
SELECT f.id, 'Strength', j.position, j.point_text FROM feedback f,
  JSON_TABLE(CONCAT('["', REPLACE(REPLACE(REPLACE(f.strengths, '\\', '\\\\'), '"', '\\"'),
    CHAR(10), '","'), '"]'), '$[*]'
    COLUMNS (position FOR ORDINALITY, point_text VARCHAR(500) PATH '$')) j
WHERE f.strengths <> '';

INSERT INTO feedback_points (feedback_id, point_type, position, point_text)
SELECT f.id, 'Gap', j.position, j.point_text FROM feedback f,
  JSON_TABLE(CONCAT('["', REPLACE(REPLACE(REPLACE(f.gaps, '\\', '\\\\'), '"', '\\"'),
    CHAR(10), '","'), '"]'), '$[*]'
    COLUMNS (position FOR ORDINALITY, point_text VARCHAR(500) PATH '$')) j
WHERE f.gaps <> '';

ALTER TABLE feedback DROP COLUMN skill_ratings, DROP COLUMN strengths, DROP COLUMN gaps;

ALTER TABLE settings
  ADD COLUMN skill_weight DECIMAL(5,4) NOT NULL DEFAULT 0.5,
  ADD COLUMN difficulty_weight DECIMAL(5,4) NOT NULL DEFAULT 0.3,
  ADD COLUMN freshness_weight DECIMAL(5,4) NOT NULL DEFAULT 0.2;

UPDATE settings SET
  skill_weight = JSON_EXTRACT(score_weights, '$.skill'),
  difficulty_weight = JSON_EXTRACT(score_weights, '$.difficulty'),
  freshness_weight = JSON_EXTRACT(score_weights, '$.freshness')
WHERE id = 1;

ALTER TABLE settings DROP COLUMN score_weights,
  ADD CONSTRAINT ck_settings_weights CHECK (
    skill_weight BETWEEN 0 AND 1 AND difficulty_weight BETWEEN 0 AND 1
    AND freshness_weight BETWEEN 0 AND 1
    AND ABS(skill_weight + difficulty_weight + freshness_weight - 1) <= 0.001);
