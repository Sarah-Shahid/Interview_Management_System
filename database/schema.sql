CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(254) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT uq_users_email UNIQUE (email),
  CONSTRAINT ck_users_role CHECK (role IN ('Interviewer','Admin'))
);

CREATE TABLE candidates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  yoe INT NOT NULL,
  notes TEXT,
  resume_text TEXT,
  CONSTRAINT ck_candidates_yoe CHECK (yoe >= 0)
);

CREATE TABLE questions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  text TEXT NOT NULL,
  category VARCHAR(30) NOT NULL,
  difficulty VARCHAR(10) NOT NULL,
  min_yoe INT,
  max_yoe INT,
  expected_points TEXT,
  follow_ups TEXT,
  estimated_minutes INT NOT NULL,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT ck_questions_category CHECK (category IN
    ('Warm-up','Core Technical','Problem Solving','Wrap-up')),
  CONSTRAINT ck_questions_difficulty CHECK (difficulty IN ('Easy','Medium','Hard')),
  CONSTRAINT ck_questions_yoe CHECK (min_yoe <= max_yoe),
  CONSTRAINT ck_questions_minutes CHECK (estimated_minutes > 0)
);

CREATE TABLE question_skills (
  id INT AUTO_INCREMENT PRIMARY KEY,
  question_id INT NOT NULL,
  tech_stack_tag VARCHAR(50) NOT NULL,
  CONSTRAINT uq_question_tag UNIQUE (question_id, tech_stack_tag),
  CONSTRAINT fk_skills_question FOREIGN KEY (question_id)
    REFERENCES questions(id) ON DELETE CASCADE
);

CREATE TABLE interviews (
  id INT AUTO_INCREMENT PRIMARY KEY,
  candidate_id INT NOT NULL,
  interviewer_id INT NOT NULL,
  role VARCHAR(100) NOT NULL,
  length_minutes INT NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'Scheduled',
  start_time DATETIME,
  end_time DATETIME,
  CONSTRAINT fk_interviews_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(id),
  CONSTRAINT fk_interviews_user FOREIGN KEY (interviewer_id) REFERENCES users(id),
  CONSTRAINT ck_interviews_length CHECK (length_minutes > 0),
  CONSTRAINT ck_interviews_status CHECK (status IN
    ('Scheduled','In Progress','Completed','Cancelled')),
  CONSTRAINT ck_interviews_times CHECK (
    end_time IS NULL OR (start_time IS NOT NULL AND end_time >= start_time))
);

CREATE TABLE interview_skills (
  id INT AUTO_INCREMENT PRIMARY KEY,
  interview_id INT NOT NULL,
  tech_stack_tag VARCHAR(50) NOT NULL,
  CONSTRAINT uq_interview_tag UNIQUE (interview_id, tech_stack_tag),
  CONSTRAINT fk_iskills_interview FOREIGN KEY (interview_id)
    REFERENCES interviews(id) ON DELETE CASCADE
);

CREATE TABLE interview_questions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  interview_id INT NOT NULL,
  question_id INT,
  adhoc_text TEXT,
  order_no INT NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'Pending',
  rating INT,
  notes TEXT,
  CONSTRAINT uq_interview_order UNIQUE (interview_id, order_no),
  CONSTRAINT fk_iq_interview FOREIGN KEY (interview_id)
    REFERENCES interviews(id) ON DELETE CASCADE,
  CONSTRAINT fk_iq_question FOREIGN KEY (question_id) REFERENCES questions(id),
  CONSTRAINT ck_iq_source CHECK ((question_id IS NULL) <> (adhoc_text IS NULL)),
  CONSTRAINT ck_iq_status CHECK (status IN ('Pending','Asked','Skipped')),
  CONSTRAINT ck_iq_rating CHECK (rating BETWEEN 1 AND 5),
  CONSTRAINT ck_iq_rating_asked CHECK (rating IS NULL OR status = 'Asked')
);

CREATE TABLE feedback (
  id INT AUTO_INCREMENT PRIMARY KEY,
  interview_id INT NOT NULL,
  skill_ratings TEXT,
  strengths TEXT,
  gaps TEXT,
  overall_rating INT,
  final_text TEXT,
  ai_assisted BOOLEAN NOT NULL DEFAULT FALSE,
  CONSTRAINT uq_feedback_interview UNIQUE (interview_id),
  CONSTRAINT fk_feedback_interview FOREIGN KEY (interview_id)
    REFERENCES interviews(id) ON DELETE CASCADE,
  CONSTRAINT ck_feedback_rating CHECK (overall_rating BETWEEN 1 AND 5)
);

CREATE TABLE settings (
  id INT NOT NULL DEFAULT 1 PRIMARY KEY,
  score_weights TEXT NOT NULL,
  freshness_window_days INT NOT NULL,
  ai_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  CONSTRAINT ck_settings_single CHECK (id = 1),
  CONSTRAINT ck_settings_window CHECK (freshness_window_days >= 0)
);

INSERT INTO settings (id, score_weights, freshness_window_days, ai_enabled)
VALUES (1, '{"skill":0.5,"difficulty":0.3,"freshness":0.2}', 30, FALSE);
