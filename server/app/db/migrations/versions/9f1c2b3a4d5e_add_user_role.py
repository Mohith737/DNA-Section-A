"""add user role

Revision ID: 9f1c2b3a4d5e
Revises: 2f5a4a0d2d5c
Create Date: 2026-02-10 00:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "9f1c2b3a4d5e"
down_revision = "2f5a4a0d2d5c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("role", sa.String(length=20), nullable=False, server_default="employee")
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("role")
