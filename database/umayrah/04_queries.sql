-- Q1: candidates ranked by overall rating (join + window function)
SELECT RANK() OVER (ORDER BY f.overall_rating DESC) AS position,
  c.name, i.role, f.overall_rating
FROM feedback f
JOIN interviews i ON i.id = f.interview_id
JOIN candidates c ON c.id = i.candidate_id
WHERE f.overall_rating IS NOT NULL
ORDER BY position, c.name;

-- Q2: completed interviews without final feedback (LEFT JOIN)
SELECT i.id AS interview_id, c.name, u.name AS interviewer, i.end_time,
  IF(f.id IS NULL, 'No report', 'Draft only') AS state
FROM interviews i
JOIN candidates c ON c.id = i.candidate_id
JOIN users u ON u.id = i.interviewer_id
LEFT JOIN feedback f ON f.interview_id = i.id
WHERE i.status = 'Completed' AND f.overall_rating IS NULL
ORDER BY i.end_time;

-- Q3: candidates rated above average (aggregation + subquery)
SELECT c.id, c.name, ROUND(AVG(f.overall_rating), 2) AS average_rating
FROM candidates c
JOIN interviews i ON i.candidate_id = c.id
JOIN feedback f ON f.interview_id = i.id
GROUP BY c.id, c.name
HAVING AVG(f.overall_rating) > (SELECT AVG(overall_rating) FROM feedback)
ORDER BY average_rating DESC, c.name;
