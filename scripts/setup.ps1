# Sets up Tech Recruit on a fresh Windows machine: Python venv, backend deps,
# frontend deps, database migration, and seed data.
# Requires: Python 3.12, Node.js 24, and a reachable MySQL 8.4 server.
# Create the database/user and copy .env.example to .env (filled in) first.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

if (-not (Test-Path "$root\.env")) {
    Write-Host "Missing $root\.env — copy .env.example to .env and fill it in first." -ForegroundColor Red
    exit 1
}

Push-Location "$root\backend"
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& ".venv\Scripts\pip.exe" install -r requirements.txt
& ".venv\Scripts\python.exe" -m alembic upgrade head
Pop-Location

Push-Location "$root\frontend"
npm install
Pop-Location

Push-Location "$root\backend"
& ".venv\Scripts\python.exe" "$root\scripts\seed.py"
Pop-Location

Write-Host "Setup complete."
Write-Host "Backend:  cd backend; .venv\Scripts\uvicorn app.main:app --reload"
Write-Host "Frontend: cd frontend; npm run dev"
