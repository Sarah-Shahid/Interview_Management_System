-- Transactions: add a candidate and schedule their interview (run once)

-- 1. COMMIT: both rows are saved together
START TRANSACTION;
INSERT INTO candidates (name, yoe, notes)
VALUES ('Areeba Zaman', 3, 'Applied for backend role');
SET @cid = LAST_INSERT_ID();                      -- id of the new candidate
SET @uid = (SELECT id FROM users WHERE email = 'usman.khalid@example.com');
INSERT INTO interviews (candidate_id, interviewer_id, role, tech_stacks, length_minutes)
VALUES (@cid, @uid, 'Backend Developer', 'Python,SQL', 45);
COMMIT;

SELECT c.name, i.role, i.status                   -- shows 1 row
FROM candidates c JOIN interviews i ON i.candidate_id = c.id
WHERE c.id = @cid;

-- 2. ROLLBACK: the change is cancelled
START TRANSACTION;
INSERT INTO candidates (name, yoe) VALUES ('Rollback Test', 1);
SELECT COUNT(*) AS before_rollback FROM candidates WHERE name = 'Rollback Test';  -- 1
ROLLBACK;
SELECT COUNT(*) AS after_rollback FROM candidates WHERE name = 'Rollback Test';   -- 0