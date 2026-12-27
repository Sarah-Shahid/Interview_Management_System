"""questions sample data, view, procedure and index

Revision ID: 0002
Revises: 0001

Executes database/aliza_questions.sql.
"""

from pathlib import Path
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[3] / "database" / "aliza_questions.sql"
_INDEX = "idx_questions_category_difficulty"


def _statements() -> list[str]:
    """Split the file the way MySQL Workbench does, including DELIMITER lines."""
    delimiter, buffer, statements = ";", [], []
    for line in _SQL.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("DELIMITER "):
            delimiter = stripped.split()[1]
        elif stripped and not stripped.startswith("--"):
            buffer.append(line)
            if stripped.endswith(delimiter):
                statements.append("\n".join(buffer).rstrip()[: -len(delimiter)])
                buffer = []
    return statements


def _has_index() -> bool:
    found = op.get_bind().exec_driver_sql(
        "SELECT 1 FROM information_schema.statistics WHERE table_schema = DATABASE() "
        f"AND table_name = 'questions' AND index_name = '{_INDEX}'"
    )
    return found.first() is not None

def upgrade() -> None:
    bind = op.get_bind()
    for statement in _statements():
        if statement.startswith("CREATE INDEX") and _has_index():
            continue
        bind.exec_driver_sql(statement)

def downgrade() -> None:
    bind = op.get_bind()
    bind.exec_driver_sql("DROP VIEW IF EXISTS v_active_question_bank")
    bind.exec_driver_sql("DROP PROCEDURE IF EXISTS add_question")
    if _has_index():
        bind.exec_driver_sql(f"DROP INDEX {_INDEX} ON questions")
