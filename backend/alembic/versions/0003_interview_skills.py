"""move interviews.tech_stacks into interview_skills (1NF)

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

_CREATE = """
CREATE TABLE interview_skills (
  id INT AUTO_INCREMENT PRIMARY KEY,
  interview_id INT NOT NULL,
  tech_stack_tag VARCHAR(50) NOT NULL,
  CONSTRAINT uq_interview_tag UNIQUE (interview_id, tech_stack_tag),
  CONSTRAINT fk_iskills_interview FOREIGN KEY (interview_id)
    REFERENCES interviews(id) ON DELETE CASCADE
)
"""


def upgrade() -> None:
    bind = op.get_bind()
    # A fresh install already has the table, because 0001 runs schema.sql.
    if sa.inspect(bind).has_table("interview_skills"):
        return
    bind.exec_driver_sql(_CREATE)
    insert = sa.text(
        "INSERT INTO interview_skills (interview_id, tech_stack_tag) VALUES (:i, :t)"
    )
    rows = bind.exec_driver_sql("SELECT id, tech_stacks FROM interviews").fetchall()
    for interview_id, stacks in rows:
        tags: dict[str, str] = {}
        for raw in (stacks or "").split(","):
            if raw.strip():
                tags.setdefault(raw.strip().lower(), raw.strip())
        for tag in tags.values():
            bind.execute(insert, {"i": interview_id, "t": tag})
    bind.exec_driver_sql("ALTER TABLE interviews DROP COLUMN tech_stacks")


def downgrade() -> None:
    bind = op.get_bind()
    bind.exec_driver_sql("ALTER TABLE interviews ADD COLUMN tech_stacks VARCHAR(500)")
    bind.exec_driver_sql(
        "UPDATE interviews i SET tech_stacks = (SELECT GROUP_CONCAT(s.tech_stack_tag "
        "ORDER BY s.id) FROM interview_skills s WHERE s.interview_id = i.id)"
    )
    bind.exec_driver_sql("DROP TABLE interview_skills")
