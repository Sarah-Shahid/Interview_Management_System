# Tech Recruit: Tech Stack and Architecture

## 1. Rule on packages

Do not install, add, upgrade or replace any package, tool, Docker image or external service without asking first and getting a yes. This includes "small" helpers. The lists below are the complete approved set. Their transitive dependencies are fine.

## 2. Runtimes and database

| Item | Version |
|---|---|
| Python | 3.12 |
| Node.js | 24 LTS (24.15 or later) |
| MySQL | 8.4 LTS, InnoDB, utf8mb4 |

The database is MySQL because the database course requires it. Do not use PostgreSQL, SQLite (including in tests) or any other database.

## 3. Backend (`backend/requirements.txt`, exact pins)

```
fastapi==0.165.0
uvicorn==0.55.0
pydantic==2.14.4
pydantic-settings==2.16.3
sqlalchemy==2.1.9
alembic==1.20.1
pymysql==1.2.4
cryptography==50.0.2
pyjwt==2.15.1
argon2-cffi==25.1.0
python-multipart==0.0.34
reportlab==5.1.2
httpx==0.29.0
httpx2==2.17.0
pytest==9.2.0
ruff==0.17.6
```

- ORM: SQLAlchemy 2.x style only (`select()`, `Mapped`, `mapped_column`). No legacy `Query` API.
- CSV: standard library `csv`.
- `httpx` is for AI calls. `httpx2` is for the FastAPI test client.

## 4. Frontend (`frontend/package.json`, exact pins, no `^` or `~`)

| Package | Version |
|---|---|
| react, react-dom | 19.3.1 |
| react-router | 8.5.3 |
| typescript | 7.0.2 |
| vite | 8.4.0 |
| @vitejs/plugin-react | 6.3.0 |
| tailwindcss, @tailwindcss/vite | 4.3.5 |
| vitest | 5.1.2 |
| @testing-library/react | 16.3.3 |
| @testing-library/dom | 10.4.2 |
| jsdom | 31.0.1 |
| @types/react | 19.3.3 |
| @types/react-dom | 19.3.0 |

- UI: Tailwind CSS v4 (configured in CSS with `@theme`, no `tailwind.config.js`) and our own components. No component library, icon package or CSS-in-JS.
- Data fetching: `fetch` through one API client module. State: React hooks and context. No state library.
- Font: system font stack. No web fonts.
- Import routing from `react-router`, not `react-router-dom`.

## 5. Hosting

Native installs only. No Docker, no container images, no `docker-compose.yml`. Three things run directly on the machine:

- **MySQL 8.4** — installed as a local service (Windows Service / systemd / brew service), reachable at `localhost:3306`.
- **Backend** — a Python virtual environment running `uvicorn app.main:app` directly on the host.
- **Frontend** — `npm run dev` (Vite dev server) for development; `npm run build` plus any static file server for a demo.

A single setup script (`scripts/setup.*`) creates the virtual environment, installs backend and frontend dependencies, runs the Alembic migration and seeds the first Admin — so starting from a clean checkout is still a small, fixed number of commands even without Docker. No cloud platform has been chosen. Do not add one without asking. HTTPS is required if the app is deployed to a real server.

## 6. Architecture

Layered modular monolith.

```
React client -> /api/v1 -> routers -> services -> repositories -> MySQL
                                        |
                                        +-> recommendation engine (pure functions)
                                        +-> AI adapter (optional) -> LLM API
```

| Layer | Does | Must not |
|---|---|---|
| Router | Parse request, check login and role, call one service | Contain business rules or queries |
| Service | Business rules, ownership checks, transactions | Return HTTP objects |
| Repository | SQLAlchemy queries | Make business decisions |
| Engine | Filter, score, fit to time | Access database, network or clock (all passed in) |
| AI adapter | Remove personal data, call LLM, handle timeout | Write to the database |

## 7. Authentication

- JWT (HS256) in a cookie: `HttpOnly`, `SameSite=Strict`, `Secure` when served over HTTPS. Never in localStorage.
- Lifetime 30 minutes, reissued on each authenticated request. The live session screen calls `GET /auth/me` every 5 minutes.
- User role and `active` are read from the database on every request.
- Passwords: Argon2id.

## 8. Environment variables (`.env.example`, placeholders only)

```
DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost:3306/tech_recruit
MYSQL_DATABASE=tech_recruit
MYSQL_USER=
MYSQL_PASSWORD=
JWT_SECRET=
COOKIE_SECURE=false
FIRST_ADMIN_NAME=
FIRST_ADMIN_EMAIL=
FIRST_ADMIN_PASSWORD=
LLM_API_URL=
LLM_API_KEY=
LLM_MODEL=
```

`MYSQL_USER`/`MYSQL_PASSWORD` must already exist in the local MySQL server (created once, manually or by `scripts/setup.*`, with privileges on `MYSQL_DATABASE` only — never the root account).

No LLM provider has been chosen. Ask before building the AI module. The app must start and work with all three `LLM_` values empty.
