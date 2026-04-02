from __future__ import annotations

import enum


class Role(str, enum.Enum):
    employee = "employee"
    manager = "manager"
    hr = "hr"
    admin = "admin"


class Permission(str, enum.Enum):
    manage_clients = "manage_clients"
    manage_projects = "manage_projects"
    manage_activities = "manage_activities"
    manage_users = "manage_users"
    manage_holidays = "manage_holidays"
    approve_timesheets = "approve_timesheets"
    view_team_reports = "view_team_reports"
    view_org_timesheets = "view_org_timesheets"
    view_org_reports = "view_org_reports"
