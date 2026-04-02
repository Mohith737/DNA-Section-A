"""add manager hierarchy and approvals

Revision ID: 1c2d3e4f5a6b
Revises: 9f1c2b3a4d5e
Create Date: 2026-02-11 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "1c2d3e4f5a6b"
down_revision = "9f1c2b3a4d5e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("manager_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_users_manager_id", ["manager_id"], unique=False)
        batch_op.create_foreign_key("fk_users_manager_id", "users", ["manager_id"], ["id"])

    op.create_table(
        "timesheet_approvals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("week_id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=30), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("from_status", sa.String(length=20), nullable=False),
        sa.Column("to_status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["week_id"], ["timesheet_weeks.id"]),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"]),
    )
    op.create_index("ix_timesheet_approvals_week_id", "timesheet_approvals", ["week_id"])
    op.create_index("ix_timesheet_approvals_action", "timesheet_approvals", ["action"])


def downgrade() -> None:
    op.drop_index("ix_timesheet_approvals_action", table_name="timesheet_approvals")
    op.drop_index("ix_timesheet_approvals_week_id", table_name="timesheet_approvals")
    op.drop_table("timesheet_approvals")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("fk_users_manager_id", type_="foreignkey")
        batch_op.drop_index("ix_users_manager_id")
        batch_op.drop_column("manager_id")
