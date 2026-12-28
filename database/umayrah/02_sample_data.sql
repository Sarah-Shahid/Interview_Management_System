-- Run once on a migrated database. IDs start at 9001 so they do not clash with app data.
START TRANSACTION;
INSERT INTO users (id, name, email, password_hash, role) VALUES
 (9001,'Sample Interviewer','sample.interviewer@example.com','not-a-real-hash','Interviewer');

INSERT INTO candidates (id, name, yoe) VALUES
 (9001,'Ali Raza',1),(9002,'Hina Khan',3),(9003,'Bilal Ahmed',6),(9004,'Sana Tariq',2),
 (9005,'Usman Ali',4),(9006,'Mahnoor Shah',8),(9007,'Hamza Iqbal',0),(9008,'Ayesha Noor',5),
 (9009,'Zain Abbas',7),(9010,'Fatima Zahra',3),(9011,'Omar Farooq',2),(9012,'Iqra Aslam',4);

INSERT INTO interviews (id, candidate_id, interviewer_id, role,
  length_minutes, status, start_time, end_time)
SELECT id, id, 9001, 'Backend Engineer', 45, 'Completed',
  TIMESTAMP('2026-12-01 10:00:00') + INTERVAL (id - 9001) DAY,
  TIMESTAMP('2026-12-01 10:45:00') + INTERVAL (id - 9001) DAY
FROM candidates WHERE id BETWEEN 9001 AND 9012;

INSERT INTO interview_skills (interview_id, tech_stack_tag)
SELECT id, 'Python' FROM interviews WHERE id BETWEEN 9001 AND 9012;

-- Interviews 9011 and 9012 deliberately have no feedback.
INSERT INTO feedback (id, interview_id, overall_rating, final_text) VALUES
 (9001,9001,3,'Good basics, needs practice with joins.'),
 (9002,9002,4,'Strong Python, clear communication.'),
 (9003,9003,5,'Excellent design and SQL depth.'),
 (9004,9004,2,'Struggled with core concepts.'),
 (9005,9005,4,'Solid problem solving.'),
 (9006,9006,5,'Senior level answers throughout.'),
 (9007,9007,3,'Promising fresh graduate.'),
 (9008,9008,4,'Good optimisation knowledge.'),
 (9009,9009,1,'Did not meet the role expectations.'),
 (9010,9010,NULL,'Draft report, not yet reviewed.');

INSERT INTO feedback_skill_ratings (feedback_id, skill, rating)
SELECT id, 'Python', COALESCE(overall_rating, 3) FROM feedback WHERE id BETWEEN 9001 AND 9010;
INSERT INTO feedback_skill_ratings (feedback_id, skill, rating)
SELECT id, 'SQL', GREATEST(COALESCE(overall_rating, 3) - 0.5, 1)
FROM feedback WHERE id BETWEEN 9001 AND 9010;

INSERT INTO feedback_points (feedback_id, point_type, position, point_text)
SELECT id, 'Strength', 1, 'Python' FROM feedback
WHERE id BETWEEN 9001 AND 9010 AND overall_rating >= 4;
INSERT INTO feedback_points (feedback_id, point_type, position, point_text)
SELECT id, 'Gap', 1, 'SQL' FROM feedback
WHERE id BETWEEN 9001 AND 9010 AND COALESCE(overall_rating, 3) <= 3;
COMMIT;
