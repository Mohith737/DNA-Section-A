"""add project is_billable

Revision ID: b3b5d8a08bbb
Revises: 26409fbc0fce
Create Date: 2026-02-11 21:46:14.731717

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b3b5d8a08bbb"
down_revision: str | Sequence[str] | None = "26409fbc0fce"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch_op:
        batch_op.add_column(
            sa.Column(
                "is_billable",
                sa.Boolean(),
                nullable=True,
                server_default=sa.text("true"),
            )
        )

    op.execute("UPDATE projects SET is_billable = true WHERE is_billable IS NULL")

    with op.batch_alter_table("projects") as batch_op:
        batch_op.alter_column(
            "is_billable",
            existing_type=sa.Boolean(),
            nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("projects") as batch_op:
        batch_op.drop_column("is_billable")
