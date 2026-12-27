USE tech_recruit_course;
-- End interview and create feedback. Run ONE statement at a time (Ctrl+Enter).

-- A) Failure: the feedback insert is rejected, so we undo the status change too
START TRANSACTION;
UPDATE interviews SET status = 'Completed', end_time = UTC_TIMESTAMP() WHERE id = 111;
INSERT INTO feedback (interview_id, overall_rating) VALUES (111, 9);  -- error: must be 1-5
ROLLBACK;
SELECT id, status, end_time FROM interviews WHERE id = 111;  -- still In Progress

-- B) Success: both changes are saved together
START TRANSACTION;
UPDATE interviews SET status = 'Completed', end_time = UTC_TIMESTAMP() WHERE id = 111;
INSERT INTO feedback (interview_id, final_text) VALUES (111, 'Draft feedback');
COMMIT;
SELECT i.status, i.end_time, f.final_text
FROM interviews i JOIN feedback f ON f.interview_id = i.id WHERE i.id = 111;
