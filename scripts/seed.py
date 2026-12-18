"""Creates the first Admin account and loads the starter question bank.

Run after `alembic upgrade head`, with `.env` already filled in.
"""

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_PROJECT_ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.user import User  # noqa: E402
from app.repositories import user_repository  # noqa: E402
from app.services import csv_import  # noqa: E402


def seed_first_admin(db) -> None:
    settings = get_settings()
    if not settings.first_admin_email:
        print("FIRST_ADMIN_EMAIL is not set; skipping admin seed.")
        return
    if user_repository.get_by_email(db, settings.first_admin_email.lower()):
        print("First admin already exists; skipping.")
        return
    user = User(
        name=settings.first_admin_name or "Admin",
        email=settings.first_admin_email.lower(),
        password_hash=hash_password(settings.first_admin_password),
        role="Admin",
        active=True,
    )
    db.add(user)
    db.commit()
    print(f"Created first Admin: {user.email}")


def seed_starter_questions(db) -> None:
    csv_path = _PROJECT_ROOT / "database" / "seed" / "questions.csv"
    result = csv_import.import_csv(db, csv_path.read_bytes())
    print(f"Starter bank: imported {result.imported}, rejected {len(result.rejected)}")
    for row in result.rejected:
        print(f"  row {row.row}: {row.reason}")


def main() -> None:
    db = SessionLocal()
    try:
        seed_first_admin(db)
        seed_starter_questions(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
