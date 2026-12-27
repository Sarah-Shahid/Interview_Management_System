-- Aliza: demo script. Migration 0002 already creates the data, view, procedure and index.

SELECT * FROM v_active_question_bank;

-- 3. Queries
-- Q1: questions per category and difficulty
SELECT category, difficulty, COUNT(*) AS total
FROM questions
GROUP BY category, difficulty
ORDER BY category, difficulty;

-- Q2: questions with two or more tags
SELECT q.id, q.text, COUNT(*) AS tag_count
FROM questions q
JOIN question_skills s ON s.question_id = q.id
GROUP BY q.id
HAVING COUNT(*) >= 2
ORDER BY tag_count DESC, q.id;

-- Q3: questions never asked
SELECT q.id, q.text
FROM questions q
WHERE NOT EXISTS (
  SELECT 1 FROM interview_questions iq
  WHERE iq.question_id = q.id AND iq.status = 'Asked')
ORDER BY q.id;

-- 4. Procedure
CALL add_question('What is a foreign key?', 'Core Technical', 'Easy', 0, 3, 5, 'SQL;Database');

-- Fails on purpose (duplicate tag), so nothing is saved. Run these two lines by hand:
-- CALL add_question('Rollback test', 'Warm-up', 'Easy', 0, 2, 5, 'Python;python');
-- SELECT * FROM questions WHERE text = 'Rollback test';

-- 5. Index analysis: category and difficulty
DROP INDEX idx_questions_category_difficulty ON questions;
ANALYZE TABLE questions;
EXPLAIN SELECT * FROM questions WHERE category = 'Core Technical' AND difficulty = 'Medium';
CREATE INDEX idx_questions_category_difficulty ON questions (category, difficulty);
EXPLAIN SELECT * FROM questions WHERE category = 'Core Technical' AND difficulty = 'Medium';

-- 6. Transaction example: add a question and its tag, then undo both
START TRANSACTION;
INSERT INTO questions (text, category, difficulty, min_yoe, max_yoe, estimated_minutes)
VALUES ('Temporary question', 'Warm-up', 'Easy', 0, 2, 5);
SET @new_id = LAST_INSERT_ID();
INSERT INTO question_skills (question_id, tech_stack_tag) VALUES (@new_id, 'Python');
SELECT * FROM questions WHERE id = @new_id;   -- 1 row inside the transaction
ROLLBACK;
SELECT * FROM questions WHERE id = @new_id;   -- 0 rows after rollback
