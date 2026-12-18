"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-16

Executes database/schema.sql verbatim, per SCHEMA.md section 1.
"""

from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

_SCHEMA_SQL = Path(__file__).resolve().parents[3] / "database" / "schema.sql"


def _statements() -> list[str]:
    text = _SCHEMA_SQL.read_text(encoding="utf-8")
    return [s.strip() for s in text.split(";") if s.strip()]


def upgrade() -> None:
    # exec_driver_sql, not op.execute, so literal colons in the settings JSON
    # are not parsed as SQLAlchemy bind parameters.
    bind = op.get_bind()
    for statement in _statements():
        bind.exec_driver_sql(statement)


def downgrade() -> None:
    bind = op.get_bind()
    for table in (
        "feedback",
        "interview_questions",
        "interviews",
        "question_skills",
        "questions",
        "candidates",
        "users",
        "settings",
    ):
        bind.exec_driver_sql(f"DROP TABLE IF EXISTS {table}")
