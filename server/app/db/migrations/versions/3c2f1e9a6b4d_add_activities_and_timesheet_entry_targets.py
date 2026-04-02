"""add activities and timesheet entry targets

Revision ID: 3c2f1e9a6b4d
Revises: 9f1c2b3a4d5e
Create Date: 2026-02-11 00:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "3c2f1e9a6b4d"
down_revision = "9f1c2b3a4d5e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "activities",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_activities_name"),
    )
    op.create_index(op.f("ix_activities_name"), "activities", ["name"], unique=False)

    with op.batch_alter_table("timesheet_entries") as batch_op:
        batch_op.add_column(sa.Column("activity_id", sa.Integer(), nullable=True))
        batch_op.alter_column("project_id", existing_type=sa.Integer(), nullable=True)
        batch_op.create_foreign_key(
            "fk_timesheet_entries_activity_id", "activities", ["activity_id"], ["id"]
        )
        batch_op.create_check_constraint(
            "ck_timesheet_entries_project_or_activity",
            "(project_id IS NOT NULL AND activity_id IS NULL) OR "
            "(project_id IS NULL AND activity_id IS NOT NULL)",
        )
        batch_op.create_index(op.f("ix_timesheet_entries_activity_id"), ["activity_id"])


def downgrade() -> None:
    with op.batch_alter_table("timesheet_entries") as batch_op:
        batch_op.drop_constraint("ck_timesheet_entries_project_or_activity", type_="check")
        batch_op.drop_index(op.f("ix_timesheet_entries_activity_id"))
        batch_op.drop_constraint("fk_timesheet_entries_activity_id", type_="foreignkey")
        batch_op.drop_column("activity_id")
        batch_op.alter_column("project_id", existing_type=sa.Integer(), nullable=False)

    op.drop_index(op.f("ix_activities_name"), table_name="activities")
    op.drop_table("activities")
