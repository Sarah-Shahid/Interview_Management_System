# Tech Recruit: Database Schema and API Contracts

This is the single source of truth for names and types. It follows the CS-220 Phase 1 ER design: 8 tables, the same columns, keys and constraints. Do not add, remove or rename anything without approval.

## 1. Schema (MySQL)

Save this block as `database/schema.sql`. The first Alembic migration executes it. SQLAlchemy models mirror it exactly.

```sql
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
  tech_stacks VARCHAR(500),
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
```

Notes:
- `settings.id` is not `AUTO_INCREMENT`: MySQL does not allow a CHECK constraint on an auto-increment column.
- `fk_iq_question` has no `ON DELETE` clause on purpose. The default blocks deletion, and MySQL does not allow a referential action on a column used in a CHECK constraint.
- All foreign keys without a clause block deletion of the referenced row.
- All `DATETIME` values are UTC.
- Relationships: candidates 1:N interviews; users 1:N interviews; interviews 1:N interview_questions; questions 0..1:N interview_questions; questions 1:N question_skills; interviews 1:0..1 feedback. `settings` stands alone.

## 2. Text column formats

| Column | Format |
|---|---|
| interviews.tech_stacks | Comma-separated tags, e.g. `Python,SQL`. A tag cannot contain a comma. |
| feedback.skill_ratings | JSON object, e.g. `{"Python":4.0,"General":3.5}` |
| feedback.strengths, gaps | Skill names, one per line |
| settings.score_weights | JSON with keys `skill`, `difficulty`, `freshness`; each 0 to 1; sum 1 |

Tags are trimmed, unique per question ignoring case, and matched ignoring case.

## 3. Business rules

### 3.1 Interview status
`Scheduled` -> `In Progress` -> `Completed`, or `Scheduled` -> `Cancelled`. No other change is allowed.
- Scheduled: interview details and question list can be edited.
- In Progress: status, rating and notes can be saved; ad-hoc questions can be added at the end.
- Completed and Cancelled: interview and questions are read-only.
- Start needs at least one question and sets `start_time`. End sets `end_time` and creates the feedback row in the same transaction.

### 3.2 Recommendation
Inputs: candidate YOE, interview tech stacks, length, settings, active questions, last-used dates, current UTC time.

1. Keep active questions that share at least one tag with the interview, plus active questions with no tags.
2. Remove questions whose YOE range excludes the candidate's YOE. A NULL bound means no limit on that side.
3. SkillMatch = matching tags / question tags. No tags: 0.5.
4. Band: Junior if YOE < 2, Mid if 2 to 5, Senior if > 5. Target: Easy, Medium, Hard. DifficultyFit: same = 1, one level away = 0.5, two = 0.
5. Last used = latest `start_time` of another interview where this question has status `Asked`. Freshness = 1 if never used, window is 0, or whole days since >= window; otherwise days since / window.
6. Score = skill × SkillMatch + difficulty × DifficultyFit + freshness × Freshness, rounded to 4 decimals.
7. Stages in order: Warm-up 10, Core Technical 50, Problem Solving 30, Wrap-up 10 (percent).
8. Use integers for time. `carry = 0`. For each stage: `budget = length_minutes * percent + carry`. Go through its questions by score descending, then id ascending. If `estimated_minutes * 100 <= budget`, select it and subtract. Otherwise try the next one. `carry = budget` left over.
9. `shortage` is true if total minutes < length and at least one stage selected all of its eligible questions (or had none) with time still left.

Stage shares, band limits and thresholds are constants in one backend config module. Generating again replaces the whole list. `score` is returned but not stored.

### 3.3 Questions on an interview
- No bank question appears twice in one interview.
- `order_no` starts at 1. After remove or reorder, renumber in one transaction. To respect `uq_interview_order`, first move rows to negative numbers, then assign final numbers.
- Setting status to `Pending` or `Skipped` sets `rating` to NULL.

### 3.4 Feedback
- A rating counts toward every tag of its question. Untagged and ad-hoc questions count under `General`.
- Skill rating = average. Strength: average >= 4. Gap: average < 3. Compare before rounding to 2 decimals.
- `overall_rating` NULL means draft. Saving as final requires 1 to 5, chosen by the user. It is never filled automatically.
- Initial `final_text` comes from a fixed template using only ratings and notes.

### 3.5 Access
- "Owner" means `interviews.interviewer_id` = current user. Only the owner changes an interview, its questions or its feedback.
- Interviewers read only their own interviews and feedback. Admins read all.
- All users see candidate id, name and yoe. `notes` and `resume_text` are returned, and candidates can be edited, only by an Admin, an interviewer who has an interview with that candidate, or anyone if the candidate has no interview yet.

## 4. API

Base path `/api/v1`. JSON field names are snake_case and match column names, in both backend and frontend. `password_hash` is never returned. Dates are ISO 8601 UTC with `Z`.

### 4.1 Common shapes

```
User      { id, name, email, role, active }
Candidate { id, name, yoe, notes, resume_text }
Question  { id, text, category, difficulty, min_yoe, max_yoe, expected_points,
            follow_ups, estimated_minutes, active, tags: string[], last_used_at }
InterviewQuestion { id, interview_id, question_id, adhoc_text, order_no, status,
                    rating, notes, question: Question | null,
                    reasons: { matched_tags, difficulty, estimated_minutes, freshness } | null }
Interview { id, candidate_id, interviewer_id, role, tech_stacks: string[],
            length_minutes, status, start_time, end_time,
            candidate_name, interviewer_name }
InterviewDetail = Interview + { questions: InterviewQuestion[], total_minutes }
Feedback  { id, interview_id, skill_ratings: {[skill]: number}, strengths: string[],
            gaps: string[], overall_rating, final_text, ai_assisted }
Page<T>   { items: T[], total, page, page_size }        // page from 1, size 20, max 100
Error     { error: { code, message, details?: [{ field, message }] } }
```

`last_used_at`, `reasons`, `candidate_name`, `interviewer_name` and `total_minutes` are computed, not stored.

### 4.2 Endpoints

Access: P public, U any logged-in user, A Admin, O owner, R owner or Admin.

| Method and path | Access | Request | Response |
|---|---|---|---|
| POST /auth/login | P | { email, password } | User, sets cookie |
| POST /auth/logout | U | | 204 |
| GET /auth/me | U | | User + { ai_enabled } |
| GET /users | A | ?page&page_size | Page<User> |
| POST /users | A | { name, email, password, role } | 201 User |
| PATCH /users/{id} | A | { name?, email?, password?, role?, active? } | User |
| GET /questions | U | ?search&tag&category&difficulty&yoe&active&page&page_size | Page<Question> |
| POST /questions | U | { text, category, difficulty, min_yoe, max_yoe, tags, expected_points, follow_ups, estimated_minutes } | 201 Question |
| GET /questions/{id} | U | | Question |
| PATCH /questions/{id} | A | any POST field, active | Question |
| POST /questions/import | A | multipart `file` | { imported, rejected: [{ row, reason }] } |
| GET /candidates | U | ?search&page&page_size | Page<{ id, name, yoe }> |
| POST /candidates | U | { name, yoe, notes?, resume_text? } | 201 Candidate |
| GET /candidates/{id} | U | | Candidate + { interviews: Interview[] } (visible ones only) |
| PATCH /candidates/{id} | see 3.5 | { name?, yoe?, notes?, resume_text? } | Candidate |
| GET /interviews | U | ?status&candidate_id&interviewer_id&from&to&page&page_size | Page<Interview> |
| POST /interviews | U | { candidate_id, role, tech_stacks, length_minutes } | 201 InterviewDetail |
| GET /interviews/{id} | R | | InterviewDetail |
| PATCH /interviews/{id} | O | { role?, tech_stacks?, length_minutes? } | InterviewDetail |
| POST /interviews/{id}/recommendations | O | | { interview: InterviewDetail, scores: {[interview_question_id]: number}, shortage } |
| POST /interviews/{id}/questions | O | exactly one of { question_id } or { adhoc_text } | 201 InterviewQuestion |
| PATCH /interviews/{id}/questions/{iq_id} | O | { status?, rating?, notes? } | InterviewQuestion |
| PUT /interviews/{id}/questions/{iq_id}/replacement | O | { question_id } | InterviewQuestion |
| DELETE /interviews/{id}/questions/{iq_id} | O | | 204 |
| PUT /interviews/{id}/questions/order | O | { ids: number[] } (all ids, new order) | InterviewDetail |
| POST /interviews/{id}/start | O | | InterviewDetail |
| POST /interviews/{id}/end | O | | InterviewDetail |
| POST /interviews/{id}/cancel | O | | InterviewDetail |
| GET /interviews/{id}/feedback | R | | Feedback |
| PUT /interviews/{id}/feedback | O | { strengths, gaps, overall_rating, final_text, ai_assisted } | Feedback |
| GET /interviews/{id}/feedback/pdf | R | | application/pdf (final only) |
| GET /settings | A | | { score_weights, freshness_window_days, ai_enabled } |
| PATCH /settings | A | any of those | same |
| POST /ai/extract | U | { text, candidate_name } | { tech_stacks, yoe } |
| POST /interviews/{id}/ai/questions | O | | { suggestions: string[] } |
| POST /interviews/{id}/ai/feedback-draft | O | | { draft } |

`from` and `to` filter on `start_time`, so interviews not yet started are excluded when they are used. AI endpoints never write to the database.

### 4.3 Error codes

| HTTP | code | When |
|---|---|---|
| 401 | NOT_AUTHENTICATED, INVALID_CREDENTIALS | No or expired session; wrong login or inactive user |
| 403 | FORBIDDEN, AI_DISABLED | Role or ownership fails; AI off |
| 404 | NOT_FOUND | Missing record |
| 409 | CONFLICT, INVALID_STATUS | Duplicate value; action not allowed in this status |
| 422 | VALIDATION_ERROR | Invalid input. Override FastAPI's default to use the Error shape. |
| 502 | AI_UNAVAILABLE | LLM failed or timed out (20 s) |
| 500 | INTERNAL_ERROR | Unexpected. No internal details in the response. |

### 4.4 Validation

Lengths follow the column sizes. TEXT inputs are limited to 15,000 characters. Email is lower-cased. Password is at least 8 characters. `estimated_minutes` and `length_minutes` are 1 to 480. `yoe`, `min_yoe`, `max_yoe` are 0 to 60. The API requires `min_yoe` and `max_yoe` and at least one tech stack on an interview. Unknown fields are rejected.

### 4.5 CSV import

UTF-8, maximum 2 MB, header row exactly:

```
text,category,difficulty,min_yoe,max_yoe,tags,expected_points,follow_ups,estimated_minutes
```

`tags` are separated by `;` and may be empty. Each row is validated like `POST /questions`. Valid rows are saved even if others fail. A row whose text already exists in the bank is rejected as a duplicate.

## 5. Change in migration 0002

`feedback.skill_ratings`, `strengths` and `gaps` moved to `feedback_skill_ratings` and
`feedback_points`. `settings.score_weights` became `skill_weight`, `difficulty_weight` and
`freshness_weight`. See `database/umayrah/`. The API shapes are unchanged.
