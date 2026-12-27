-- Transactions: add a candidate and schedule their interview

-- 1. COMMIT: all rows are saved together
START TRANSACTION;
INSERT INTO candidates (name, yoe, notes)
VALUES ('Areeba Zaman', 3, 'Applied for backend role');
SET @cid = LAST_INSERT_ID();                      -- id of the new candidate
SET @uid = (SELECT id FROM users WHERE email = 'usman.khalid@example.com');
INSERT INTO interviews (candidate_id, interviewer_id, role, length_minutes)
VALUES (@cid, @uid, 'Backend Developer', 45);
SET @iid = LAST_INSERT_ID();                      -- id of the new interview
INSERT INTO interview_skills (interview_id, tech_stack_tag)
VALUES (@iid, 'Python'), (@iid, 'SQL');           -- one row per skill (1NF)
COMMIT;

SELECT c.name, i.role, i.status, s.tech_stack_tag -- shows 2 rows, one per skill
FROM candidates c
JOIN interviews i ON i.candidate_id = c.id
JOIN interview_skills s ON s.interview_id = i.id
WHERE c.id = @cid;

-- 2. ROLLBACK: the change is cancelled
START TRANSACTION;
INSERT INTO candidates (name, yoe) VALUES ('Rollback Test', 1);
SELECT COUNT(*) AS before_rollback FROM candidates WHERE name = 'Rollback Test';  -- 1
ROLLBACK;
SELECT COUNT(*) AS after_rollback FROM candidates WHERE name = 'Rollback Test';   -- 0