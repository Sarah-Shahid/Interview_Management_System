USE tech_recruit_course;

-- Q1: average rating per interview
SELECT i.id, c.name AS candidate, COUNT(iq.rating) AS rated_questions,
       ROUND(AVG(iq.rating),2) AS average_rating
FROM interviews i
JOIN candidates c ON c.id = i.candidate_id
LEFT JOIN interview_questions iq ON iq.interview_id = i.id
WHERE i.status = 'Completed'
GROUP BY i.id, c.name
ORDER BY average_rating DESC;

-- Q2: full interview with its questions
SELECT i.id, c.name AS candidate, u.name AS interviewer, iq.order_no,
       COALESCE(q.text, iq.adhoc_text) AS question, iq.status, iq.rating
FROM interviews i
JOIN candidates c ON c.id = i.candidate_id
JOIN users u ON u.id = i.interviewer_id
JOIN interview_questions iq ON iq.interview_id = i.id
LEFT JOIN questions q ON q.id = iq.question_id
WHERE i.id = 101
ORDER BY iq.order_no;

-- Q3: busiest interviewers (at or above the average workload)
SELECT u.id, u.name, COUNT(i.id) AS total_interviews
FROM users u
JOIN interviews i ON i.interviewer_id = u.id
WHERE i.status <> 'Cancelled'
GROUP BY u.id, u.name
HAVING COUNT(i.id) >= (
    SELECT AVG(load_count) FROM (
        SELECT COUNT(*) AS load_count FROM interviews
        WHERE status <> 'Cancelled' GROUP BY interviewer_id
    ) AS workloads)
ORDER BY total_interviews DESC;

-- View: interview summary (one row per interview)
CREATE OR REPLACE VIEW v_interview_summary AS
SELECT i.id AS interview_id, c.name AS candidate, u.name AS interviewer,
       i.role, i.status, i.start_time,
       (SELECT GROUP_CONCAT(s.tech_stack_tag ORDER BY s.id SEPARATOR ', ')
          FROM interview_skills s WHERE s.interview_id = i.id) AS tech_stacks,
       (SELECT COUNT(*) FROM interview_questions q
         WHERE q.interview_id = i.id) AS questions,
       (SELECT ROUND(AVG(q.rating),2) FROM interview_questions q
         WHERE q.interview_id = i.id) AS average_rating
FROM interviews i
JOIN candidates c ON c.id = i.candidate_id
JOIN users u ON u.id = i.interviewer_id;

SELECT * FROM v_interview_summary ORDER BY interview_id;
