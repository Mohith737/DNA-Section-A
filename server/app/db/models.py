from __future__ import annotations

import enum
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.roles import Role
from app.db.base import Base


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    projects: Mapped[list[Project]] = relationship("Project", back_populates="client")


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("client_id", "name", name="uq_projects_client_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    is_billable: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
        default=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    client: Mapped[Client] = relationship("Client", back_populates="projects")
    entries: Mapped[list[TimesheetEntry]] = relationship("TimesheetEntry", back_populates="project")


class Activity(Base):
    __tablename__ = "activities"
    __table_args__ = (UniqueConstraint("name", name="uq_activities_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    entries: Mapped[list[TimesheetEntry]] = relationship(
        "TimesheetEntry", back_populates="activity"
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200))
    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=True
    )
    auth_provider: Mapped[str] = mapped_column(String(50), default="google")
    oauth_sub: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role: Mapped[str] = mapped_column(String(20), default=Role.employee.value)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    manager: Mapped[User | None] = relationship(
        "User", remote_side="User.id", back_populates="direct_reports"
    )
    direct_reports: Mapped[list[User]] = relationship("User", back_populates="manager")

    entries: Mapped[list[TimesheetEntry]] = relationship("TimesheetEntry", back_populates="user")
    weeks: Mapped[list[TimesheetWeek]] = relationship("TimesheetWeek", back_populates="user")


class TimesheetEntry(Base):
    __tablename__ = "timesheet_entries"
    __table_args__ = (
        CheckConstraint(
            "(project_id IS NOT NULL AND activity_id IS NULL) OR "
            "(project_id IS NULL AND activity_id IS NOT NULL)",
            name="ck_timesheet_entries_project_or_activity",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id"), index=True, nullable=True
    )
    activity_id: Mapped[int | None] = mapped_column(
        ForeignKey("activities.id"), index=True, nullable=True
    )
    work_date: Mapped[date] = mapped_column(Date, index=True)
    minutes: Mapped[int] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship("User", back_populates="entries")
    project: Mapped[Project | None] = relationship("Project", back_populates="entries")
    activity: Mapped[Activity | None] = relationship("Activity", back_populates="entries")


class TimesheetStatus(str, enum.Enum):
    draft = "draft"
    submitted = "submitted"
    manager_approved = "manager_approved"
    hr_approved = "hr_approved"
    approved = "approved"


class TimesheetApprovalAction(str, enum.Enum):
    submit = "submit"
    manager_approve = "manager_approve"
    manager_reject = "manager_reject"
    hr_approve = "hr_approve"
    hr_reject = "hr_reject"


class TimesheetWeek(Base):
    __tablename__ = "timesheet_weeks"
    __table_args__ = (UniqueConstraint("user_id", "week_start", name="uq_timesheet_weeks_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    week_start: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[TimesheetStatus] = mapped_column(String(20), default=TimesheetStatus.draft)

    user: Mapped[User] = relationship("User", back_populates="weeks")
    approvals: Mapped[list[TimesheetApproval]] = relationship(
        "TimesheetApproval", back_populates="week", cascade="all, delete-orphan"
    )


class TimesheetApproval(Base):
    __tablename__ = "timesheet_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    week_id: Mapped[int] = mapped_column(ForeignKey("timesheet_weeks.id"), index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(30), index=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    from_status: Mapped[str] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    week: Mapped[TimesheetWeek] = relationship("TimesheetWeek", back_populates="approvals")
    actor: Mapped[User | None] = relationship("User")


class Holiday(Base):
    __tablename__ = "holidays"
    __table_args__ = (UniqueConstraint("date", "name", name="uq_holidays_date_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    date: Mapped[date] = mapped_column(Date, index=True)
