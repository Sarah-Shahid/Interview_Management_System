CREATE OR REPLACE VIEW v_final_feedback_report AS
SELECT f.id AS feedback_id, i.id AS interview_id, c.name AS candidate, c.yoe,
  i.role, u.name AS interviewer, i.start_time, f.overall_rating,
  (SELECT GROUP_CONCAT(CONCAT(s.skill, ': ', s.rating) ORDER BY s.skill SEPARATOR ', ')
     FROM feedback_skill_ratings s WHERE s.feedback_id = f.id) AS skill_ratings,
  (SELECT GROUP_CONCAT(p.point_text ORDER BY p.position SEPARATOR ', ')
     FROM feedback_points p
     WHERE p.feedback_id = f.id AND p.point_type = 'Strength') AS strengths,
  (SELECT GROUP_CONCAT(p.point_text ORDER BY p.position SEPARATOR ', ')
     FROM feedback_points p
     WHERE p.feedback_id = f.id AND p.point_type = 'Gap') AS gaps,
  f.final_text, f.ai_assisted
FROM feedback f
JOIN interviews i ON i.id = f.interview_id
JOIN candidates c ON c.id = i.candidate_id
JOIN users u ON u.id = i.interviewer_id
WHERE f.overall_rating IS NOT NULL;

DROP TRIGGER IF EXISTS trg_feedback_completed_only;
DELIMITER //
CREATE TRIGGER trg_feedback_completed_only
BEFORE INSERT ON feedback
FOR EACH ROW
BEGIN
  IF NOT EXISTS (SELECT 1 FROM interviews
                 WHERE id = NEW.interview_id AND status = 'Completed') THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Feedback is allowed only for completed interviews';
  END IF;
END //
DELIMITER ;
