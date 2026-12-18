# Tech Recruit: Product Requirements Document

Related files: `TECH_STACK.md` (tools and architecture), `SCHEMA.md` (data, API, business rules), `CLAUDE.md` (coding rules).

## 1. Problem

Interviewers are often assigned an interview at short notice. Before it, they read the resume and job description (JD) and write questions that fit the role and years of experience (YOE), plus some generic questions. This takes 30 to 60 minutes. Afterwards they write feedback from memory, which takes more time and loses detail. Questions get repeated across candidates and quality differs between interviewers.

## 2. Product

Tech Recruit is a web application for preparing, conducting and reviewing technical interviews. A question bank is built once and reused. For each interview, the interviewer enters the YOE and tech stacks, receives a suggested question list, records ratings and notes during the interview, and gets a feedback report at the end. AI assistance is optional. Every core feature works with AI off.

Client: DataQuartz (contact: Engr. Dawood Mehmood). The project is also the CS-220 database course project.

Success targets:
- Preparation takes under 10 minutes.
- The question list appears within 3 seconds for a bank of up to 5,000 questions.
- The report appears within 5 seconds of ending an interview.

## 3. Users

| Role | Can do |
|---|---|
| Interviewer | View, search and **add** bank questions. Manage candidates and their own interviews, conduct them, write and export feedback. |
| Admin | Everything an Interviewer can do, plus: edit, deactivate and re-activate questions, import CSV, manage users, change settings, view all interviews and feedback (read-only for other people's interviews). |

Interviewers adding questions is a team decision made after Phase 1. It changes permissions only, not the database.

## 4. Core features (must build)

1. **Login and roles.** Email and password. Session ends after 30 minutes of inactivity, but not during a live interview.
2. **Question bank.** Add, edit, deactivate, search, filter by tag, category, difficulty and YOE. CSV import with a reason for each rejected row. A question with no tags is a generic question.
3. **Candidates.** Name, YOE, notes, optional resume text, interview history.
4. **Interview setup.** Candidate, role, tech stacks, length in minutes.
5. **Recommendation.** Rule-based and explainable. Shows tag match, difficulty, estimated minutes and freshness for each question. Questions asked recently rank lower.
6. **List editing.** Add, remove, swap and reorder. Add one-off (ad-hoc) questions. Show total minutes against interview length.
7. **Live session.** One question at a time with expected points and follow-ups. Mark Asked or Skipped, rate 1 to 5, type notes. Autosave. Restore after reload. Show progress and elapsed time.
8. **Feedback.** Built from ratings and notes without AI: rating per skill, strengths, gaps, notes per question, overall rating chosen by the interviewer. Editable. PDF export. Same layout for every interview.
9. **Settings.** Score weights, freshness window, AI on/off.
10. **Lists.** Interviews filtered by interviewer, candidate, date and status. Last-used date of each question.

## 5. Optional features (build only after all core features pass their tests)

- Suggest tech stacks and YOE from pasted JD or resume text.
- Suggest extra questions. They are added only on approval, as ad-hoc questions.
- Draft feedback text from ratings and notes.

The interviewer reviews every AI output before it is saved. Name, email and phone number are removed before text is sent to the AI service.

## 6. User flows

**A. Build the bank.** Log in, open Questions, add a question or (Admin) import a CSV, review rejected rows.

**B. Prepare.** New interview, pick or create a candidate, enter role, tech stacks and length, generate the list, edit it. The interview stays `Scheduled`.

**C. Conduct.** Open a `Scheduled` interview, press Start (`In Progress`), work through the questions, press End, confirm (`Completed`).

**D. Review.** Read the generated report, edit it, choose the overall rating, save, export PDF.

**E. Cancel.** A `Scheduled` interview can be cancelled (`Cancelled`).

## 7. Screens

| Screen | Access |
|---|---|
| Login | Public |
| Interviews list (home) | All |
| New interview | All |
| Interview setup (list editor) | Owner |
| Live session | Owner |
| Feedback report | Owner, Admin (read) |
| Question bank and question form | All (edit and import: Admin) |
| Candidates list and detail | All |
| Users, Settings | Admin |

## 8. Interface requirements

- Professional, plain, business application. Solid colors only. No gradients.
- No emojis anywhere.
- No marketing language, slogans, catchphrases or jargon. Labels state the action: "Start interview", "Save question".
- Product name shown as "Tech Recruit".
- Desktop: latest two versions of Chrome, Firefox, Edge. A question can be marked, rated and noted in at most 3 interactions.
- Every screen has loading, empty and error states.

## 9. Out of scope

Do not build any of these:
- Live speech-to-text or audio/video recording
- AI grading of answers
- Hire or reject decisions, recommendations or fields
- Panel interviews or real-time sync, WebSockets
- Analytics dashboard or charts
- Embeddings, vector search, search over past interviews
- Interview templates
- Applicant tracking system, calendar or email integration
- Resume file upload or parsing (pasted text only)
- Public sign-up, password reset by email, social login
- Candidate-facing pages
- Deleting questions, users, candidates or interviews from the interface
- Multiple organisations, languages other than English, dark mode, native mobile app
- Code editor or coding test runner

## 10. Build order

Finish and test each stage before starting the next.

1. Project setup, database, first Admin account
2. Login, roles, user management
3. Question bank and CSV import
4. Candidates and interview setup
5. Recommendation engine (with unit tests) and list editor
6. Live session
7. Feedback and PDF
8. Settings and remaining lists
9. Starter bank of at least 150 questions, then a full end-to-end run
10. Optional AI features

## 11. Defaults awaiting DataQuartz confirmation

| Item | Default |
|---|---|
| YOE bands | Junior below 2, Mid 2 to 5, Senior above 5 |
| Score weights | Skill 0.5, difficulty 0.3, freshness 0.2 |
| Freshness window | 30 days |
| Stage time shares | Warm-up 10%, Core Technical 50%, Problem Solving 30%, Wrap-up 10% |
| Rating scale | 1 to 5; strength 4 or above, gap below 3 |
| Session timeout | 30 minutes |
| AI timeout | 20 seconds |
