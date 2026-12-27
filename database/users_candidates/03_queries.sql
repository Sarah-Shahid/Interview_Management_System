-- Query 1 (LEFT JOIN + aggregation): interviews handled by each interviewer
SELECT u.id, u.name,
       COUNT(i.id) AS total_interviews,                  -- 0 if they have none
       SUM(CASE WHEN i.status = 'Completed' THEN 1 ELSE 0 END) AS completed
FROM users u
LEFT JOIN interviews i ON i.interviewer_id = u.id        -- keeps users with no interviews
WHERE u.role = 'Interviewer'
GROUP BY u.id, u.name
ORDER BY total_interviews DESC, u.name;

-- Query 2 (subquery): candidates with more experience than average
SELECT name, yoe
FROM candidates
WHERE yoe > (SELECT AVG(yoe) FROM candidates)            -- average is calculated first
ORDER BY yoe DESC, name;

-- Query 3 (correlated subquery): candidates never interviewed
SELECT c.id, c.name, c.yoe
FROM candidates c
WHERE NOT EXISTS (SELECT 1 FROM interviews i
                  WHERE i.candidate_id = c.id)           -- no interview row for this candidate
ORDER BY c.id;