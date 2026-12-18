#!/usr/bin/env bash
# Sets up Tech Recruit on a fresh macOS/Linux machine: Python venv, backend
# deps, frontend deps, database migration, and seed data.
# Requires: Python 3.12, Node.js 24, and a reachable MySQL 8.4 server.
# Create the database/user and copy .env.example to .env (filled in) first.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ ! -f "$root/.env" ]; then
    echo "Missing $root/.env — copy .env.example to .env and fill it in first." >&2
    exit 1
fi

cd "$root/backend"
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
./.venv/bin/pip install -r requirements.txt
./.venv/bin/python -m alembic upgrade head

cd "$root/frontend"
npm install

cd "$root/backend"
./.venv/bin/python "$root/scripts/seed.py"

echo "Setup complete."
echo "Backend:  cd backend && .venv/bin/uvicorn app.main:app --reload"
echo "Frontend: cd frontend && npm run dev"
