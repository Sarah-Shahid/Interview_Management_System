-- Sample data for users and candidates. Run this file only once.
START TRANSACTION;   -- all rows are saved together

-- One hash of a random password, so these demo accounts cannot be logged into
SET @h = '$argon2id$v=19$m=65536,t=3,p=4$GVu34U6jAmPV6VGs2SR2BA$98aNzOOBRd8WXSW7Re+DGeomj6ERppDWOy0SUKwA+w0';

-- 10 users: 2 admins and 8 interviewers (one inactive)
INSERT INTO users (name, email, password_hash, role, active) VALUES
('Hina Tariq',    'hina.tariq@example.com',    @h, 'Admin',       TRUE),
('Bilal Ahmed',   'bilal.ahmed@example.com',   @h, 'Admin',       TRUE),
('Usman Khalid',  'usman.khalid@example.com',  @h, 'Interviewer', TRUE),
('Mariam Iqbal',  'mariam.iqbal@example.com',  @h, 'Interviewer', TRUE),
('Hamza Sheikh',  'hamza.sheikh@example.com',  @h, 'Interviewer', TRUE),
('Ayesha Raza',   'ayesha.raza@example.com',   @h, 'Interviewer', TRUE),
('Fahad Mirza',   'fahad.mirza@example.com',   @h, 'Interviewer', TRUE),
('Sana Javed',    'sana.javed@example.com',    @h, 'Interviewer', TRUE),
('Omar Farooq',   'omar.farooq@example.com',   @h, 'Interviewer', TRUE),
('Zainab Aslam',  'zainab.aslam@example.com',  @h, 'Interviewer', FALSE);

-- 12 candidates covering junior (<2), mid (2-5) and senior (>5) experience
INSERT INTO candidates (name, yoe, notes, resume_text) VALUES
('Ali Hassan',     0,  'Fresh graduate',          'BS Software Engineering; Java projects'),
('Noor Fatima',    1,  'Strong internship',       'Six-month React internship'),
('Saad Malik',     1,  NULL,                      'Junior Python developer'),
('Iqra Nadeem',    2,  'Referred by a colleague', 'Django and MySQL'),
('Danish Qureshi', 3,  NULL,                      'Node.js backend developer'),
('Laiba Anwar',    4,  'Prefers remote work',     'React and TypeScript'),
('Talha Yousaf',   5,  NULL,                      'Java and Spring developer'),
('Rabia Saleem',   6,  'Team lead experience',    'Python, FastAPI, AWS'),
('Kamran Butt',    8,  NULL,                      'Database administrator'),
('Mehwish Khan',   10, 'Architect role',          'Microservices and cloud design'),
('Junaid Akhtar',  2,  'Available immediately',   'QA automation engineer'),
('Hira Shahzad',   7,  NULL,                      'DevOps engineer');

COMMIT;