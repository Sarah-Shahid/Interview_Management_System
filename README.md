# Tech Recruit

Interview management and question recommendation system.

Interviewers spend 30 to 60 minutes reading a resume and job description and writing questions before each interview, then write feedback from memory afterwards. Tech Recruit keeps a reusable question bank, suggests a question list for each interview, records ratings and notes during the interview, and builds a draft feedback report from them.

## Features

- Login with two roles: Interviewer and Admin
- Question bank with tech stack tags, difficulty, experience range and estimated time
- CSV import of questions (Admin)
- Candidate records and interview history
- Rule-based recommendation using skill match, difficulty fit and freshness
- Question list editing: add one-off questions, reorder and remove
- Live session: mark questions Asked or Skipped, rate 1 to 5, take notes, with autosave
- Draft feedback report with strengths and gaps, editable, with PDF export
- User management and recommendation settings (Admin)

AI assistance is planned as an optional feature and is not implemented yet.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Database | MySQL 8.4 |
| Authentication | JWT in an HttpOnly cookie, Argon2id password hashing |
| PDF export | ReportLab |
| Testing | pytest, Vitest |

## Getting started

### Requirements

- Python 3.12
- Node.js 24.15 or later
- MySQL 8.4

### 1. Clone the repository

```bash
git clone https://github.com/Sarah-Shahid/Interview_Management_System.git
cd Interview_Management_System
```

### 2. Create the database

Run in the MySQL shell as root, using your own password:

```sql
CREATE DATABASE tech_recruit;
CREATE USER 'tech_recruit_app'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON tech_recruit.* TO 'tech_recruit_app'@'localhost';
GRANT ALL PRIVILEGES ON tech_recruit_test.* TO 'tech_recruit_app'@'localhost';
```

### 3. Configure the environment

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

Fill in `DATABASE_URL`, the `MYSQL_*` values, `JWT_SECRET` (a long random string) and the `FIRST_ADMIN_*` values. Leave the `LLM_*` values empty. Do not commit `.env`.

### 4. Run the setup script

```bash
./scripts/setup.ps1         # Windows (PowerShell)
bash scripts/setup.sh       # macOS or Linux
```

This installs dependencies, creates the tables, creates the first Admin account and loads the starter questions.

### 5. Start the app

Backend, in one terminal:

```bash
cd backend
.venv\Scripts\uvicorn app.main:app --reload       # Windows
./.venv/bin/uvicorn app.main:app --reload         # macOS or Linux
```

Frontend, in a second terminal:

```bash
cd frontend
npm run dev
```

Open http://localhost:5173 and log in with the first Admin email and password.

## Tests

From `backend`:

```bash
.venv\Scripts\pytest              # Windows
./.venv/bin/pytest                # macOS or Linux
```

From `frontend`:

```bash
npm test
npm run build
```

## Project structure

```
backend/     FastAPI application, migrations and tests
frontend/    React application
database/    schema.sql and starter questions
scripts/     setup and seed scripts
Docs/        requirements, schema, tech stack and operations guide
```

## Documentation

- [Product requirements](Docs/PRD.md)
- [Database schema and API](Docs/SCHEMA.md)
- [Tech stack and architecture](Docs/TECH_STACK.md)
- [Operations guide](Docs/OPERATIONS.md)

## Team

| Name | Registration No. |
|---|---|
| Umayrah Masood Malik | 553742 |
| Sarah Shahid | 546132 |
| Abeeha Noor | 554497 |
| Aliza Batool | 572908 |

BESE-16, Fall 2026. Developed for the Software Engineering and CS-220 Database courses, with DataQuartz (NSTP) as the client.

## Database: feedback and settings

Files are in `database/umayrah/`. `alembic upgrade head` applies `01_schema.sql`.
Run the others once, in order, from the project root:

```
mysql -u root -p tech_recruit -e "source database/umayrah/02_sample_data.sql"
mysql -u root -p tech_recruit -e "source database/umayrah/03_view_trigger.sql"
```

`04_queries.sql`, `05_index.sql` and `06_transaction.sql` are demonstration scripts.
