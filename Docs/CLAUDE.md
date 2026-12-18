# Tech Recruit: AI Rules and Coding Standards

Read `PRD.md`, `TECH_STACK.md` and `SCHEMA.md` before writing any code.

# STRICT AI CODING RULES & GUARDRAILS

You are operating as a senior software engineer. You MUST adhere to the following rules at all times. Violations of these rules are strictly unacceptable.

## 1. SECRETS & ENVIRONMENT VARIABLES (.env)
- NEVER hardcode API keys, tokens, passwords, or secrets anywhere in the codebase.
- NEVER read, modify, or expose the contents of `.env` or `.env.local` files. Only reference `.env.example`.
- ALWAYS access secrets via environment variables (e.g., `process.env.VARIABLE_NAME`) strictly inside server-side code.
- NEVER expose secret keys to client-side/frontend components or public prefixes (like `NEXT_PUBLIC_`).

## 2. ARCHITECTURE & SCOPE DISCIPLINE
- Strictly follow `PRD.md`, `TECH_STACK.md`, and `SCHEMA.md` as the single source of truth.
- NEVER build features marked as "Out of Scope" or add unrequested boilerplate/extras.
- NEVER invent new database columns, tables, or API endpoints without explicitly asking for confirmation first.

## 3. PACKAGE & VERSION CONTROL
- NEVER install new npm/pip packages or third-party libraries without asking permission first.
- Use ONLY the exact frameworks, libraries, and versions specified in `TECH_STACK.md`. Do not use deprecated syntax or hallucinated methods. If unsure of a current API, ask me to provide the documentation.

## 4. CODE MODULARITY & ANTI-DRIFT
- NEVER rewrite or overwrite an entire existing file when only a small change is needed. Output targeted edits only.
- NEVER delete or break existing working functionality, comments, or tests unless explicitly instructed.
- Keep all components and modules small, single-purpose, and under 150 lines of code. Split large files into smaller sub-components.

## 5. MANDATORY SECURITY & VALIDATION
- NEVER skip authentication checks, authorization rules, or server-side input validation.
- NEVER trust client-side data. Always validate and sanitize inputs on the backend before touching the database.
- Ensure database queries respect Row-Level Security (RLS) and user ownership at all times.

## 6. DEBUGGING PROTOCOL (NO DOOM LOOPS)
- When fixing an error, identify the root cause first—do NOT apply blind band-aid fixes or suppress errors with empty `try/catch` blocks or `@ts-ignore`.
- If a fix does not resolve the issue after two attempts, STOP writing code, explain what is failing, and ask me how to proceed.

---

# How the rules apply to this project

- Backend secrets are read with `pydantic-settings` in `backend/app/core/config.py` only. This is the Python equivalent of `process.env`.
- This project uses Vite: any variable starting with `VITE_` is public. Never put a secret in one.
- MySQL has no Row-Level Security. Enforce the access rules in `SCHEMA.md` 3.5 in the service layer, filtering queries by user, and test them.
- You may edit `.env.example` with empty placeholders. Never create or edit `.env`.
- If two documents conflict, or something is not specified, stop and ask. Order of authority for data: `SCHEMA.md`.

# Folder structure

```
SE_Proj/
  Docs/
    CLAUDE.md  PRD.md  TECH_STACK.md  SCHEMA.md
    Project_Proposal_DataQuartz (2).docx
    Phase1_Requirements_ER_Design (2).docx
    srs_tech_recruit.docx
  scripts/          setup.ps1 / setup.sh, seed.py
  .env.example  .gitignore
  database/         schema.sql, seed/questions.csv
  backend/
    requirements.txt  alembic/
    app/
      main.py
      core/         config, security, errors, constants
      db/           session
      models/       one file per table
      schemas/      Pydantic request and response models
      routers/      one file per resource
      services/     business rules
      repositories/ queries
      engine/       recommendation (pure functions)
      ai/           adapter, redaction
    tests/          unit/, api/
  frontend/
    package.json
    src/
      api/          client.ts, types.ts, one file per resource
      components/   shared UI
      features/     auth, questions, candidates, interviews, session, feedback, admin
      hooks/  routes/  styles/theme.css
```

No Docker files anywhere in the project (no `Dockerfile`, `docker-compose.yml`, `nginx.conf`) — hosting is native installs only (`TECH_STACK.md` section 5). Do not create other top-level folders without asking.

# Coding standards

## General
- 150 lines is the limit for every source and test file. `schema.sql`, lock files and data files are exempt.
- Clear names. No abbreviations except `id` and those in `SCHEMA.md`. Comments explain why, not what.
- No dead code, placeholder data, `TODO` stubs or `print`/`console.log` in committed code.

## Python
- Type hints on every function. `ruff check` passes. snake_case; PascalCase classes.
- Use Pydantic models with `extra="forbid"` for all request bodies.
- Queries use SQLAlchemy expressions. Never build SQL by joining strings.
- One transaction per service action; roll back on any failure.
- Schema changes: ask first, then update `SCHEMA.md`, `schema.sql`, the model and a new Alembic migration together. Never edit an applied migration.

## TypeScript and React
- `strict` mode. No `any`, no `@ts-ignore`. Function components only.
- `src/api/types.ts` mirrors `SCHEMA.md` 4.1 exactly, with snake_case fields.
- Components never call `fetch` directly.
- Never use `dangerouslySetInnerHTML`.

## Error handling
- Services raise typed errors (`NotFoundError`, `ForbiddenError`, `ConflictError`, `InvalidStatusError`). One handler in `core/errors.py` converts them to the Error shape.
- Never catch an error only to ignore it. Log unexpected errors with a traceback; never log passwords, tokens, resume text or notes.
- The API client turns error responses into one `ApiError` type. 401 goes to Login. Form errors appear next to their fields. Other errors show a plain message with a retry button.

## Autosave
- Track unsaved changes. Send them every 5 seconds, on question change, and when the page is hidden (`fetch` with `keepalive`).
- Show "Saving", "Saved" or "Not saved". Keep unsaved changes and retry after a failure. Do not allow End interview while changes are unsaved.

# Styling

- Tailwind utilities with color tokens defined once in `styles/theme.css`. No hex values in components.
- Solid colors only. No gradients, glows, glass effects or decorative animation. No emojis. No slogans or catchy wording.
- Light theme: white surfaces, `#F5F6F8` page background, `#1F2937` text, `#4B5563` secondary text, `#D1D5DB` borders, `#1E3A5F` primary, `#B91C1C` danger, `#166534` success, `#92400E` warning.
- Left sidebar navigation, page title with primary action at top right, data in tables, labelled form fields.
- Small corner radius (4 to 6 px), 4 px spacing grid, body text 14 to 16 px.
- Visible keyboard focus, sufficient contrast, status shown in words and not by color alone.
- Buttons use sentence case verbs. Confirm before End interview and Cancel interview.

# Testing and workflow

- Write tests with each feature. Never delete, skip or weaken an existing test to make it pass.
- Required: unit tests for every rule in `SCHEMA.md` 3.2 and 3.4; API tests for each endpoint including wrong role and wrong owner; status transition tests.
- API tests run against a separate MySQL test database, never the development one.
- Follow the build order in `PRD.md` section 10. Before each stage, state the plan and the files you will touch, and wait for approval.
- After each stage run `ruff check`, `pytest`, `tsc` and `vitest`, report the real results, and stop.
