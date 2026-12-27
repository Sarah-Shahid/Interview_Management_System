-- Aliza: questions and question_skills
-- Sample data, view, procedure and index. Migration 0002 runs this file.

-- 1. Sample data (questions first, then tags)
INSERT IGNORE INTO questions
  (id, text, category, difficulty, min_yoe, max_yoe, expected_points, estimated_minutes, active)
VALUES
  (101,'Describe a project you built from start to finish.','Warm-up','Easy',0,20,'Ownership and clarity',5,TRUE),
  (102,'What is the difference between WHERE and HAVING?','Core Technical','Easy',0,2,'Rows versus groups',5,TRUE),
  (103,'How do you prevent SQL injection in a Python application?','Core Technical','Medium',2,5,'Parameterised queries',8,TRUE),
  (104,'How would you stream a large query result in Python?','Core Technical','Hard',5,20,'Generators, server-side cursors',10,TRUE),
  (105,'How does React fetch data from a JavaScript API?','Core Technical','Medium',2,5,'Effects, loading and error states',8,TRUE),
  (106,'Explain normalisation up to third normal form.','Core Technical','Medium',1,6,'1NF, 2NF, 3NF',10,TRUE),
  (107,'Find the second highest salary in a table.','Problem Solving','Easy',0,3,'Subquery or LIMIT with OFFSET',10,TRUE),
  (108,'Design a job queue using Python and SQL.','Problem Solving','Hard',5,20,'Locking and retries',15,TRUE),
  (109,'Reverse a string without using built-in reverse.','Problem Solving','Easy',0,2,'Loop or two pointers',8,TRUE),
  (110,'How do you handle feedback on your code?','Wrap-up','Easy',0,20,'Openness and examples',4,TRUE),
  (111,'What would you like to learn next?','Wrap-up','Easy',0,20,'Curiosity',3,TRUE),
  (112,'Explain how Python 2 handles integer division.','Core Technical','Easy',0,2,'Outdated question',5,FALSE);

INSERT IGNORE INTO question_skills (question_id, tech_stack_tag) VALUES
  (102,'SQL'), (103,'Python'), (103,'SQL'), (104,'Python'), (104,'SQL'),
  (105,'React'), (105,'JavaScript'), (106,'SQL'), (107,'SQL'),
  (108,'Python'), (108,'SQL'), (109,'JavaScript'), (112,'Python');

-- 2. View: active question bank
CREATE OR REPLACE VIEW v_active_question_bank AS
SELECT q.id, q.text, q.category, q.difficulty, q.min_yoe, q.max_yoe,
       q.estimated_minutes,
       COALESCE(GROUP_CONCAT(s.tech_stack_tag ORDER BY s.tech_stack_tag SEPARATOR ', '),
                'Generic') AS tags
FROM questions q
LEFT JOIN question_skills s ON s.question_id = q.id
WHERE q.active = TRUE
GROUP BY q.id;

-- 3. Procedure: add a question with its tags (tags separated by ';')
DROP PROCEDURE IF EXISTS add_question;
DELIMITER $$
CREATE PROCEDURE add_question(
  IN p_text TEXT, IN p_category VARCHAR(30), IN p_difficulty VARCHAR(10),
  IN p_min_yoe INT, IN p_max_yoe INT, IN p_minutes INT, IN p_tags VARCHAR(500))
BEGIN
  DECLARE v_id INT;
  DECLARE v_tag VARCHAR(500);
  DECLARE v_rest VARCHAR(500) DEFAULT COALESCE(p_tags, '');
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    RESIGNAL;
  END;

  START TRANSACTION;
  INSERT INTO questions (text, category, difficulty, min_yoe, max_yoe, estimated_minutes)
  VALUES (p_text, p_category, p_difficulty, p_min_yoe, p_max_yoe, p_minutes);
  SET v_id = LAST_INSERT_ID();

  WHILE v_rest <> '' DO
    SET v_tag = TRIM(SUBSTRING_INDEX(v_rest, ';', 1));
    IF LOCATE(';', v_rest) > 0 THEN
      SET v_rest = SUBSTRING(v_rest, LOCATE(';', v_rest) + 1);
    ELSE
      SET v_rest = '';
    END IF;
    IF v_tag <> '' THEN
      INSERT INTO question_skills (question_id, tech_stack_tag) VALUES (v_id, v_tag);
    END IF;
  END WHILE;
  COMMIT;
  SELECT v_id AS new_question_id;
END$$
DELIMITER ;

-- 4. Index
CREATE INDEX idx_questions_category_difficulty ON questions (category, difficulty);
