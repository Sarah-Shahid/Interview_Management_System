-- View: each candidate's interviews, interviewer and overall rating
CREATE OR REPLACE VIEW v_candidate_history AS
SELECT c.id   AS candidate_id,
       c.name AS candidate_name,
       c.yoe,
       i.id   AS interview_id,
       i.role AS applied_role,
       i.status,
       i.start_time,
       u.name AS interviewer_name,
       f.overall_rating                              -- NULL until feedback is final
FROM candidates c
LEFT JOIN interviews i ON i.candidate_id = c.id      -- keeps candidates with no interview
LEFT JOIN users u      ON u.id = i.interviewer_id
LEFT JOIN feedback f   ON f.interview_id = i.id;

-- Show that the view works
SELECT candidate_name, applied_role, status, interviewer_name, overall_rating
FROM v_candidate_history
ORDER BY interview_id IS NULL, candidate_name        -- interviewed candidates first
LIMIT 10;