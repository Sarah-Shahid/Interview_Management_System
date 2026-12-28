"""normalize feedback and settings to 1NF

Revision ID: 0004
Revises: 0003
"""

from pathlib import Path

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[3] / "database" / "umayrah" / "01_schema.sql"


def upgrade() -> None:
    bind = op.get_bind()
    for statement in _SQL.read_text(encoding="utf-8").split(";"):
        if statement.strip():
            bind.exec_driver_sql(statement.strip())


def downgrade() -> None:
    raise NotImplementedError("Recreate the database to go back.")
