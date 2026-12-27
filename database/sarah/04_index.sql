USE tech_recruit_course;

-- Temporary bulk rows: with only 14 rows an index shows no real difference
SET SESSION cte_max_recursion_depth = 5000;
INSERT INTO interviews
(id,candidate_id,interviewer_id,role,length_minutes,status,start_time)
WITH RECURSIVE seq (n) AS (
    SELECT 1 UNION ALL SELECT n + 1 FROM seq WHERE n < 5000
)
SELECT 10000 + n, 101, 101, 'Load test', 30,
       IF(MOD(n,4) = 0, 'Cancelled', 'Completed'),
       DATE_SUB('2026-10-31', INTERVAL MOD(n,365) DAY)
FROM seq;
ANALYZE TABLE interviews;

-- BEFORE (screenshot both)
EXPLAIN SELECT id, start_time FROM interviews
WHERE status = 'Completed' AND start_time >= '2026-10-01' AND start_time < '2026-10-08';
EXPLAIN ANALYZE SELECT id, start_time FROM interviews
WHERE status = 'Completed' AND start_time >= '2026-10-01' AND start_time < '2026-10-08';

CREATE INDEX idx_interviews_status_start ON interviews (status, start_time);
ANALYZE TABLE interviews;

-- AFTER (screenshot both)
EXPLAIN SELECT id, start_time FROM interviews
WHERE status = 'Completed' AND start_time >= '2026-10-01' AND start_time < '2026-10-08';
EXPLAIN ANALYZE SELECT id, start_time FROM interviews
WHERE status = 'Completed' AND start_time >= '2026-10-01' AND start_time < '2026-10-08';

-- Cleanup (the index stays)
DELETE FROM interviews WHERE id >= 10000;
