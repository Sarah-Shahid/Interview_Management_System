# Operations Guide — Tech Recruit

Everything needed to take this project from a bare machine to a running app:
what to install, how to configure it, how it starts up, and how each part of
the system works together. This file assumes nothing is already set up.

---

## 1. What this project is

Tech Recruit is an interview management and question recommendation system.
An Interviewer creates a candidate and an interview, the system recommends a
list of questions sized to the interview length and the candidate's
experience, the Interviewer runs the interview against that list (marking
each question Asked/Skipped with a 1–5 rating and notes), and at the end the
system auto-builds a feedback report that the Interviewer reviews, finalizes,
and exports as a PDF. An Admin manages user accounts and the scoring
settings used by the recommendation engine.

This build implements every "Must" requirement from the SRS. AI-assisted
question generation/scoring (SRS sections AI-1…AI-10) is explicitly **out of
scope** — the `ai_enabled` column exists in the database for future use but
nothing in this codebase turns it on.

Architecture: a layered modular monolith.

```
Browser (React SPA)
   │  JSON over HTTPS, credentials: "include"
   ▼
FastAPI app  (Router → Service → Repository)
   │  SQLAlchemy ORM
   ▼
MySQL 8
```

- **Routers** (`backend/app/routers/`) — HTTP boundary only: parse the
  request, call one service function, return its result. No business logic.
- **Services** (`backend/app/services/`) — all business rules: access
  control, status-machine checks, validation beyond basic types, orchestration
  across repositories.
- **Repositories** (`backend/app/repositories/`) — thin SQLAlchemy query
  layer. No business logic.
- **Engine** (`backend/app/engine/recommendation.py`) — a pure function with
  no DB, network, or clock access. Every input (including "now") is passed
  in, which is what makes it unit-testable with fixed examples and, later,
  swappable for a different scoring strategy without touching the rest of
  the app.

---

## 2. Software to install on a new machine

Only three things are required. No Docker, no Redis, no message broker, no
Nginx, no C/C++ build toolchain, no GTK/Cairo runtime.

| # | Software | Version used in this build | Why |
|---|----------|------------------------------|-----|
| 1 | **Python** | 3.12 pinned in config; built and tested on 3.14.8 (no prebuilt-wheel problems found) | Runs the FastAPI backend. `pip` comes bundled. |
| 2 | **Node.js** | 24.x (works with any current LTS) | Builds/runs the React frontend. `npm` comes bundled. |
| 3 | **MySQL Server** | 8.0 / 8.4 (Community Edition) | The database. Includes the `mysql` CLI client. |

Optional but convenient: **Git**, to clone the repository.

### Why these specific packages were chosen (dependency-free-ness)

The package list was deliberately chosen so that `pip install` and
`npm install` are the *only* things you ever need to run — no separate
native library, compiler, or system service beyond MySQL itself:

- **PyMySQL** (pure Python) instead of `mysqlclient`, which needs MySQL's C
  headers and a compiler to build on Windows.
- **ReportLab** (pure Python, PDF export) instead of `WeasyPrint`, which
  needs the GTK3/Cairo/Pango native runtime — a well-known pain point on
  Windows.
- **Argon2 (`argon2-cffi`) + PyJWT** for password hashing / JWT — both ship
  prebuilt wheels for Windows/macOS/Linux.
- A custom regex-based email type (`app/schemas/common.py:EmailAddress`)
  instead of Pydantic's `EmailStr`, which needs the optional
  `email-validator` package — avoided to keep the dependency list exactly as
  short as `requirements.txt` states.
- FastAPI / SQLAlchemy / Alembic / Uvicorn / Pydantic all install from
  prebuilt wheels on every common platform.

The only other requirement is **internet access the first time** you run
`pip install` / `npm install`, to pull packages from PyPI/npm. After that,
the app makes no outbound network calls at runtime (AI is excluded, so there
is no external API call anywhere in the running system).

---

## 3. One-time machine setup

### 3.1 Install the three prerequisites

- Python 3.12+ — https://www.python.org/downloads/ (check "Add to PATH" on
  Windows).
- Node.js 20 LTS or newer — https://nodejs.org/.
- MySQL Server 8.0+ — https://dev.mysql.com/downloads/mysql/. During
  install, set a root password you'll remember, or note it down.

Verify each is on PATH:

```bash
python --version      # or: python3 --version
node --version
npm --version
mysql --version
```

### 3.2 Create the database and an application user

Connect as root (you'll be prompted for the root password):

```bash
mysql -u root -p
```

Then, at the `mysql>` prompt:

```sql
CREATE DATABASE tech_recruit;
CREATE USER 'tech_recruit_app'@'localhost' IDENTIFIED BY 'ChooseAStrongPassword';
GRANT ALL PRIVILEGES ON tech_recruit.* TO 'tech_recruit_app'@'localhost';
GRANT ALL PRIVILEGES ON tech_recruit_test.* TO 'tech_recruit_app'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

(The second `GRANT` is pre-emptive: it lets the app user create and use a
`tech_recruit_test` database later, for running the backend test suite,
without needing root again. MySQL allows granting on a database name before
it exists.)

### 3.3 Clone the project and configure `.env`

```bash
git clone https://github.com/Sarah-Shahid/Interview_Management_System.git
cd Interview_Management_System/
cp .env.example .env          # on Windows: copy .env.example .env
```

Edit `.env` and fill in every value:

```ini
DATABASE_URL=mysql+pymysql://tech_recruit_app:ChooseAStrongPassword@localhost:3306/tech_recruit
MYSQL_DATABASE=tech_recruit
MYSQL_USER=tech_recruit_app
MYSQL_PASSWORD=ChooseAStrongPassword
JWT_SECRET=<a long random string — e.g. output of `python -c "import secrets;print(secrets.token_hex(32))"`>
COOKIE_SECURE=false
FIRST_ADMIN_NAME=Admin
FIRST_ADMIN_EMAIL=admin@techrecruit.local
FIRST_ADMIN_PASSWORD=<pick a real password, 8+ characters>
LLM_API_URL=
LLM_API_KEY=
LLM_MODEL=
TEST_DATABASE_URL=
```

Notes:
- `COOKIE_SECURE` must stay `false` for plain `http://localhost` development
  (browsers refuse `Secure` cookies over non-HTTPS). Set it to `true` only
  once the app is served over HTTPS in a real deployment.
- `LLM_*` fields exist in config for a future AI integration and are unused
  by anything in this codebase — leave them blank.
- `TEST_DATABASE_URL` is optional; leave it blank and the test suite will
  automatically use `<database name from DATABASE_URL>_test`
  (`tech_recruit_test` by default).
- **Never commit `.env`.** It's already in `.gitignore`. Only
  `.env.example` (with no real secrets) is tracked in git.

### 3.4 Run the setup script

From the project root:

```bash
# Windows (PowerShell):
./scripts/setup.ps1

# macOS/Linux:
chmod +x scripts/setup.sh
./scripts/setup.sh
```

This script, in order:
1. Checks `.env` exists (fails fast with a clear message if not).
2. Creates a Python virtual environment at `backend/.venv` (skips if it
   already exists).
3. `pip install -r backend/requirements.txt`.
4. `alembic upgrade head` — creates all 8 tables in your MySQL database from
   `database/schema.sql`, plus a single default row in `settings`.
5. `npm install` in `frontend/`.
6. Runs `scripts/seed.py`, which creates the first Admin account (from the
   `FIRST_ADMIN_*` values in `.env`) and imports the ~39 starter questions
   in `database/seed/questions.csv`.

If you'd rather run these steps by hand (e.g. to see each one's output),
see §3.5 below — `setup.ps1`/`setup.sh` are just that sequence automated.

### 3.5 Manual setup (equivalent to the script, step by step)

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m alembic upgrade head
# macOS/Linux:
./.venv/bin/pip install -r requirements.txt
./.venv/bin/python -m alembic upgrade head

cd ../frontend
npm install

cd ../backend
# Windows:
.venv\Scripts\python ..\scripts\seed.py
# macOS/Linux:
./.venv/bin/python ../scripts/seed.py
```

---

## 4. Running the app day-to-day

Two processes, run in two terminals, from the project root:

**Backend** (http://localhost:8000):
```bash
cd backend
# Windows:
.venv\Scripts\uvicorn app.main:app --reload
# macOS/Linux:
./.venv/bin/uvicorn app.main:app --reload
```

**Frontend** (http://localhost:5173):
```bash
cd frontend
npm run dev
```

Open http://localhost:5173 in a browser and log in with the
`FIRST_ADMIN_EMAIL` / `FIRST_ADMIN_PASSWORD` from your `.env`.

The frontend's dev server proxies `/api/*` requests to
`http://localhost:8000` (configured in `frontend/vite.config.ts`), and the
backend's CORS policy (`backend/app/main.py`) only allows
`http://localhost:5173` as an origin. If you need to serve the frontend from
a different host/port, update both of those.

A quick health check without logging in: `curl http://localhost:8000/health`
→ `{"status":"ok"}`.

### Production-style run (no `--reload`, built frontend)

```bash
# Backend:
cd backend
./.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

# Frontend: build static files, then serve them with any static file server
cd frontend
npm run build          # outputs to frontend/dist/
npm run preview        # or serve dist/ with nginx, etc.
```

For a real deployment you would also set `COOKIE_SECURE=true` (requires
HTTPS), update the CORS `allow_origins` list in `main.py` to the real
frontend origin, and update the Vite proxy/base URL accordingly. That wiring
is intentionally left as a deployment-specific step, not baked into this
native-install build.

---

## 5. Running the test suites

**Backend** (pytest creates/uses a separate `..._test` database per §3.2,
so it never touches your real data):

```bash
cd backend
.venv\Scripts\pytest -q         # Windows
./.venv/bin/pytest -q           # macOS/Linux
```
36 tests: 8 unit tests for the recommendation engine (fixed-example scoring,
tag/YOE filtering, freshness decay, tie-breaks, stage-budget shortage) and
28 API tests covering auth, questions, candidates, interviews, feedback, and
settings — including wrong-role, wrong-owner, and invalid-status-transition
cases.

**Backend lint:**
```bash
.venv\Scripts\ruff check .      # Windows
./.venv/bin/ruff check .        # macOS/Linux
```

**Frontend type-check, build, and tests:**
```bash
cd frontend
npx tsc --noEmit     # type-check only
npm run build        # type-check + production bundle
npm test             # vitest run
```

---

## 6. How the system actually works

### 6.1 Authentication

- `POST /api/v1/auth/login` with `{email, password}` → the password is
  checked with Argon2id (`app/core/security.py`); on success a JWT
  (HS256, 30-minute expiry, payload `{sub: user_id, exp: ...}`) is set as an
  **HttpOnly, SameSite=Strict** cookie named `tech_recruit_session`. The
  token is never exposed to frontend JavaScript (no `localStorage`).
- Every authenticated request re-validates that cookie
  (`get_current_user` dependency) and **reissues a fresh 30-minute cookie on
  each call** — so an active user's session keeps sliding forward, and an
  idle one expires 30 minutes after their last request.
- `POST /api/v1/auth/logout` clears the cookie.
- Two roles: `Interviewer` and `Admin`. `require_admin` gates
  Admin-only routes (user management, settings, question edits/CSV import).
- "Owner" access: an interview can only be modified by the Interviewer who
  created it (`interviewer_id`), checked in `interview_access.py`. An Admin
  is not automatically an owner of every interview — ownership is about the
  specific interviewer who ran it, not the role.

### 6.2 Question bank

- A question has: free text, a category (`Warm-up` / `Core Technical` /
  `Problem Solving` / `Wrap-up`), a difficulty (`Easy`/`Medium`/`Hard`), an
  optional `min_yoe`/`max_yoe` range (no range = open to any experience
  level), expected points, follow-ups, an estimated time in minutes, zero or
  more tech-stack tags (a question with **no tags is "generic"** and is
  eligible for any interview's tag set), and an `active` flag
  (deactivated instead of deleted, so historical interviews keep referencing
  it).
- Any logged-in user can list/create questions; only an Admin can
  patch/deactivate one or import a CSV (`app/routers/questions.py`).
- CSV import (`app/services/csv_import.py`): header must be exactly
  `text,category,difficulty,min_yoe,max_yoe,tags,expected_points,follow_ups,estimated_minutes`,
  max 2 MB, tags separated by `;`. Each row is validated independently —
  **valid rows are saved even if other rows in the same file are rejected**
  (duplicate text, bad category/difficulty, non-numeric YOE/minutes, etc.),
  and the response lists exactly which rows were rejected and why.

### 6.3 Candidates and interviews

- A candidate has a name, years of experience (`yoe`), optional notes, and
  optional resume text.
- Candidate `notes`/`resume_text` are visible only to: an Admin, the
  Interviewer who owns an interview for that candidate, or anyone if the
  candidate has **no** interview yet (`candidate_service._can_see_details`).
  Once any interviewer books an interview with them, only that interviewer
  (or an Admin) can see the sensitive fields.
- An interview records: candidate, interviewer (the creator), role, a list
  of tech-stack tags, a target length in minutes, and a status.
- Status machine: `Scheduled → In Progress → Completed`, or
  `Scheduled → Cancelled`. The question list can only be edited (add/
  remove/reorder/replace) while `Scheduled`; an ad-hoc question can also be
  added while `In Progress` (for a question that comes up live and isn't in
  the bank). Starting requires at least one question on the list.

### 6.4 The recommendation engine (`app/engine/recommendation.py`)

Pure function, no side effects — everything it needs is passed as an
argument, including "now" (for testability and because it has no clock
access by design). Given a candidate's YOE, the interview's tags, its
target length, the Admin-configured score weights/freshness window, and the
full active question list, it does:

1. **Eligibility filter**: drop any question whose tags don't overlap the
   interview's tags at all (a question with no tags always passes this —
   it's generic), and drop any question whose `min_yoe`/`max_yoe` doesn't
   include the candidate's YOE.
2. **YOE band → target difficulty**: Junior (YOE < 2) → Easy, Mid (2–5) →
   Medium, Senior (> 5) → Hard.
3. **Score each eligible question**:
   `score = w_skill·SkillMatch + w_difficulty·DifficultyFit + w_freshness·Freshness`
   - `SkillMatch` = fraction of the question's own tags that are in the
     interview's tag set (1.0 if fully matched, 0.5 for a generic/tagless
     question, partial otherwise).
   - `DifficultyFit` = 1.0 if the question's difficulty equals the target,
     0.5 if one level off, 0.0 if two levels off.
   - `Freshness` = 1.0 if never used, or if the configured freshness window
     is 0 days; otherwise it rises linearly from 0 (just used) back to 1.0
     once `freshness_window_days` have passed since it was last asked in a
     completed interview.
   - The three weights come from `settings.score_weights` (Admin-editable,
     must sum to 1.0) and `settings.freshness_window_days`.
4. **Group by stage and budget time**: questions are bucketed by category
   into the four stages in order (`Warm-up`, `Core Technical`,
   `Problem Solving`, `Wrap-up`), each stage gets a percentage of the total
   interview length (10% / 50% / 30% / 10%), and within each stage
   candidates are picked highest-score-first (ties broken by ascending
   question id, for determinism) as long as they fit the stage's remaining
   time budget. **Unused budget carries over** into the next stage, so if
   `Warm-up` has no eligible questions at all, its whole 10% share rolls
   into `Core Technical`'s budget.
5. **Shortage flag**: if a stage picks every eligible candidate it has and
   still has unused budget left over, that's a sign the question bank is too
   thin for that stage/tag/difficulty combination — surfaced to the
   Interviewer as `shortage: true` on the response so they know to add more
   questions or accept a shorter session.

Generating recommendations (`POST /api/v1/interviews/{id}/recommendations`)
**replaces** the interview's current question list entirely — it's meant to
be re-run (e.g. after editing tags) while still `Scheduled`.

### 6.5 Live session

- One question at a time in the UI; the Interviewer marks it `Asked` or
  `Skipped`, and if `Asked`, gives a 1–5 rating plus free-text notes.
  (`rating` is only valid when `status = 'Asked'` — enforced by a DB check
  constraint, not just the API.)
- Notes/rating autosave 5 seconds after the last keystroke
  (`frontend/src/hooks/useAutosave.ts`), and flush immediately on
  `visibilitychange`/`pagehide` (tab switch, close, navigation) so nothing
  is lost if the browser is closed mid-interview. The UI also flushes
  explicitly before moving to the next/previous question or ending the
  interview.
- An ad-hoc question (one not in the bank, typed live) can be added at any
  point while `Scheduled` or `In Progress`.

### 6.6 Feedback and PDF export

- Ending an interview (`POST /api/v1/interviews/{id}/end`) moves it to
  `Completed` and, in the same transaction, auto-builds a **draft**
  feedback record (`feedback_service.build_draft`):
  - Ratings are averaged per tag across every `Asked` question (an
    untagged/ad-hoc question's rating counts toward a "General" bucket).
  - Any skill averaging **≥ 4.0** becomes a listed strength; any averaging
    **< 3.0** becomes a listed gap.
  - A template `final_text` is generated from the skill averages and a
    per-question note log.
- The Interviewer reviews the draft, can edit strengths/gaps/final text
  freely, and must set an `overall_rating` (1–5) before saving it as final
  (`PUT /api/v1/interviews/{id}/feedback` — rejected with 422 if the rating
  is missing or out of range).
- PDF export (`GET /api/v1/interviews/{id}/feedback/pdf`, via ReportLab)
  is blocked with `409 CONFLICT` until the feedback has that final
  `overall_rating` set — you can't export a draft.

### 6.7 Admin settings

- `GET/PATCH /api/v1/settings` (Admin-only): the three score weights (must
  sum to exactly 1.0, enforced by a Pydantic validator) and the freshness
  window in days. Changes only affect recommendations generated *after* the
  change — nothing is retroactively rescored.

---

## 7. Database reference

8 tables, defined in `database/schema.sql` (the single source of truth —
the first Alembic migration just executes this file verbatim) and mirrored
exactly in `backend/app/models/`:

| Table | Purpose | Notable constraints |
|---|---|---|
| `users` | Login accounts | unique email; role in `('Interviewer','Admin')` |
| `candidates` | Interview subjects | `yoe >= 0` |
| `questions` | The question bank | category/difficulty domain checks; `min_yoe <= max_yoe`; `estimated_minutes > 0` |
| `question_skills` | Tags on a question | unique `(question_id, tag)`; cascades on question delete |
| `interviews` | One interview booking | status domain check; `end_time >= start_time` when both set |
| `interview_questions` | The ordered list for one interview | unique `(interview_id, order_no)`; exactly one of `question_id`/`adhoc_text` set; `rating` only valid when `status='Asked'` |
| `feedback` | One report per interview | unique `interview_id`; `overall_rating` 1–5 when set |
| `settings` | Single global row (`id` fixed to 1) | `score_weights` is a JSON string; `ai_enabled` exists but unused in this build |

Migrations live in `backend/alembic/versions/`. To add a schema change
later: edit `database/schema.sql` as the spec, then
`cd backend && alembic revision -m "..."` and write the migration, then
`alembic upgrade head`.

---

## 8. API surface (base path `/api/v1`)

All routes except `/auth/login` require the session cookie.

| Method & path | Who | Purpose |
|---|---|---|
| `POST /auth/login` | anyone | Log in, sets session cookie |
| `POST /auth/logout` | logged in | Clears session cookie |
| `GET /auth/me` | logged in | Current user + `ai_enabled` flag |
| `GET /users` | Admin | List users |
| `POST /users` | Admin | Create a user |
| `PATCH /users/{id}` | Admin | Update a user (role, active, password, etc.) |
| `GET /questions` | logged in | List/search/filter questions |
| `POST /questions` | logged in | Create a question |
| `GET /questions/{id}` | logged in | Get one question |
| `PATCH /questions/{id}` | Admin | Update/deactivate a question |
| `POST /questions/import` | Admin | CSV bulk import |
| `GET /candidates` | logged in | List candidates (summary) |
| `POST /candidates` | logged in | Create a candidate |
| `GET /candidates/{id}` | logged in | Candidate detail (notes/resume gated) |
| `PATCH /candidates/{id}` | logged in | Update a candidate |
| `GET /interviews` | logged in | List interviews (filterable by status) |
| `POST /interviews` | logged in | Create an interview (status=Scheduled) |
| `GET /interviews/{id}` | logged in | Full interview detail incl. question list |
| `PATCH /interviews/{id}` | owner | Update role/tags/length while Scheduled |
| `POST /interviews/{id}/recommendations` | owner | (Re)generate the question list |
| `POST /interviews/{id}/start` | owner | Scheduled → In Progress |
| `POST /interviews/{id}/end` | owner | In Progress → Completed; builds draft feedback |
| `POST /interviews/{id}/cancel` | owner | Scheduled → Cancelled |
| `POST /interviews/{id}/questions` | owner | Add a question (bank or ad-hoc) |
| `PATCH /interviews/{id}/questions/{iq_id}` | owner | Mark Asked/Skipped, set rating/notes |
| `PUT /interviews/{id}/questions/{iq_id}/replacement` | owner | Swap in a different bank question |
| `DELETE /interviews/{id}/questions/{iq_id}` | owner | Remove from the list (while Scheduled) |
| `PUT /interviews/{id}/questions/order` | owner | Reorder the list |
| `GET /interviews/{id}/feedback` | read access | Get the (draft or final) feedback |
| `PUT /interviews/{id}/feedback` | owner | Edit and finalize feedback |
| `GET /interviews/{id}/feedback/pdf` | read access | Export the final report as PDF (409 if not final) |
| `GET /settings` | Admin | Current score weights / freshness window |
| `PATCH /settings` | Admin | Update them |

Error responses are JSON: `{"error": {"code": "...", "message": "...", "details": [...]}}`
with codes like `NOT_FOUND`, `FORBIDDEN`, `CONFLICT`, `INVALID_STATUS`,
`NOT_AUTHENTICATED`, `INVALID_CREDENTIALS`, `VALIDATION_ERROR`.

---

## 9. Project layout

```
Interview_Management_System/
  .env.example          # template for .env — copy and fill in, never commit the real .env
  Docs/                  # PRD.md, TECH_STACK.md, SCHEMA.md, CLAUDE.md, OPERATIONS.md (this file), originals
  database/
    schema.sql           # the single source of truth for the DB schema
    seed/questions.csv    # ~39 starter questions imported by scripts/seed.py
  scripts/
    setup.ps1 / setup.sh  # one-shot fresh-machine setup
    seed.py               # creates first Admin + imports the starter question bank
  backend/
    app/
      core/               # config, constants, security (JWT/Argon2/cookies), error types
      db/                  # SQLAlchemy engine/session
      engine/              # the pure recommendation engine
      models/              # one file per table (SQLAlchemy 2.x)
      schemas/             # Pydantic request/response models
      repositories/        # thin DB query layer, one file per table
      services/            # business logic, one file per feature area
      routers/             # FastAPI endpoints, one file per feature area
      main.py              # app assembly, CORS, router registration
    alembic/               # migrations
    tests/
      unit/                 # recommendation engine, no DB
      api/                  # endpoint tests against a real test MySQL DB
    requirements.txt, pyproject.toml (ruff/pytest config)
  frontend/
    src/
      api/                  # typed fetch wrappers, one file per feature area
      components/           # shared UI (Button, Modal, FormField, etc.)
      features/             # one folder per screen area (auth, questions, candidates, interviews, session, feedback, admin)
      hooks/useAutosave.ts   # debounced autosave used by the live session
      routes/index.tsx       # route tree, auth/role guards
      styles/theme.css        # Tailwind v4 design tokens
    package.json, tsconfig.json, vite.config.ts
```

---

## 10. Troubleshooting

- **"Missing .env" from the setup script** — copy `.env.example` to `.env`
  and fill in every value before running the script.
- **Alembic can't connect / "Access denied for user"** — double check
  `DATABASE_URL` in `.env` matches the user/password/database you created
  in §3.2, and that MySQL is actually running (`mysql -u root -p` should
  connect).
- **Login succeeds in Postman/curl but not in the browser** — check that
  `COOKIE_SECURE=false` in `.env` when running over plain `http://`, and
  that the frontend really is being accessed at `http://localhost:5173`
  (the CORS allow-list in `main.py` is exact-origin, not wildcard).
- **pytest fails to create the test database** — the app's MySQL user needs
  `CREATE DATABASE` privilege scoped to `..._test`, or just grant it on
  `*.*` during setup; see §3.2's second `GRANT` line.
- **CSV import rejects every row** — the header line must match
  `EXPECTED_HEADER` in `app/services/csv_import.py` *exactly*, including
  column order and names; a single extra space or renamed column fails the
  whole file before any row is even read.
