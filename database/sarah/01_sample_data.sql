USE tech_recruit_course;

-- TEMPORARY parent rows (users, candidates: Abeeha; questions: Aliza).
-- Replace with their scripts when ready, keeping ids 101 onwards.
INSERT INTO users (id,name,email,password_hash,role) VALUES
(101,'Ayesha Khan','ayesha@demo.local','demo-hash','Interviewer'),
(102,'Bilal Ahmed','bilal@demo.local','demo-hash','Interviewer'),
(103,'Hina Malik','hina@demo.local','demo-hash','Admin');

INSERT INTO candidates (id,name,yoe) VALUES
(101,'Ali Raza',1),(102,'Sana Tariq',3),(103,'Usman Iqbal',6),(104,'Maryam Noor',2),
(105,'Hamza Sheikh',4),(106,'Zara Abbas',8),(107,'Omar Farooq',0);

INSERT INTO questions (id,text,category,difficulty,min_yoe,max_yoe,estimated_minutes) VALUES
(101,'Tell us about a recent project.','Warm-up','Easy',0,20,5),
(102,'List versus tuple in Python?','Core Technical','Easy',0,5,6),
(103,'Explain database indexing.','Core Technical','Medium',2,8,8),
(104,'Design a rate limiter.','Problem Solving','Hard',4,20,15),
(105,'Any questions for us?','Wrap-up','Easy',0,20,5);

-- Sarah: 10 Completed (Umayrah's feedback needs them), 1 In Progress, 2 Scheduled, 1 Cancelled
INSERT INTO interviews
(id,candidate_id,interviewer_id,role,length_minutes,status,start_time,end_time) VALUES
(101,101,101,'Junior Developer',30,'Completed','2026-11-02 09:00','2026-11-02 09:30'),
(102,102,101,'Backend Engineer',45,'Completed','2026-11-04 10:00','2026-11-04 10:45'),
(103,103,102,'Senior Engineer',60,'Completed','2026-11-09 11:00','2026-11-09 12:00'),
(104,104,102,'QA Engineer',30,'Completed','2026-11-12 09:00','2026-11-12 09:30'),
(105,105,101,'Data Engineer',45,'Completed','2026-11-16 14:00','2026-11-16 14:45'),
(106,106,103,'Tech Lead',60,'Completed','2026-11-20 10:00','2026-11-20 11:00'),
(107,107,101,'Intern',30,'Completed','2026-11-24 09:00','2026-11-24 09:30'),
(108,102,102,'Full Stack Developer',45,'Completed','2026-12-01 15:00','2026-12-01 15:45'),
(109,103,101,'Architect',60,'Completed','2026-12-07 10:00','2026-12-07 11:00'),
(110,105,103,'Backend Engineer',45,'Completed','2026-12-10 11:00','2026-12-10 11:45'),
(111,104,101,'Developer',45,'In Progress','2026-12-20 09:00',NULL),
(112,101,102,'Developer',30,'Scheduled',NULL,NULL),
(113,106,101,'Manager',45,'Scheduled',NULL,NULL),
(114,107,103,'Intern',30,'Cancelled',NULL,NULL);

INSERT INTO interview_skills (interview_id,tech_stack_tag) VALUES
(101,'Python'),(102,'Python'),(102,'SQL'),(103,'Java'),(104,'SQL'),(105,'SQL'),
(105,'Python'),(106,'React'),(107,'JavaScript'),(108,'React'),(109,'Python'),
(110,'SQL'),(111,'Python'),(112,'Java'),(113,'SQL'),(114,'JavaScript');

INSERT INTO interview_questions
(interview_id,question_id,adhoc_text,order_no,status,rating) VALUES
(101,101,NULL,1,'Asked',4),(101,102,NULL,2,'Asked',3),
(102,102,NULL,1,'Asked',5),(102,103,NULL,2,'Asked',4),
(103,104,NULL,1,'Asked',4),(104,103,NULL,1,'Asked',2),
(105,103,NULL,1,'Asked',5),(106,104,NULL,1,'Asked',3),
(107,101,NULL,1,'Asked',3),(107,105,NULL,2,'Skipped',NULL),
(108,NULL,'How do you review code?',1,'Asked',4),
(109,104,NULL,1,'Asked',5),(110,103,NULL,1,'Asked',4),
(111,102,NULL,1,'Asked',3),(111,103,NULL,2,'Pending',NULL),
(112,101,NULL,1,'Pending',NULL);
