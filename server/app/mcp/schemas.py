from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, model_validator


class TimesheetEntriesListIn(BaseModel):
    from_date: date
    to_date: date


class TimesheetEntryCreateIn(BaseModel):
    project_id: int | None = Field(default=None, gt=0)
    activity_id: int | None = Field(default=None, gt=0)
    work_date: date
    minutes: int = Field(ge=1, le=1440)
    description: str | None = Field(default=None, min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_target(self) -> TimesheetEntryCreateIn:
        if (self.project_id is None and self.activity_id is None) or (
            self.project_id is not None and self.activity_id is not None
        ):
            raise ValueError("Provide exactly one of project_id or activity_id")
        return self


class TimesheetEntryUpdateIn(BaseModel):
    entry_id: int = Field(gt=0)
    minutes: int | None = Field(default=None, ge=1, le=1440)
    description: str | None = Field(default=None, min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_payload(self) -> TimesheetEntryUpdateIn:
        if self.minutes is None and self.description is None:
            raise ValueError("Provide at least one of minutes or description")
        return self


class TimesheetEntryDeleteIn(BaseModel):
    entry_id: int = Field(gt=0)


class TimesheetWeekSubmitIn(BaseModel):
    week_start: date


class ProjectsListIn(BaseModel):
    client_id: int | None = Field(default=None, gt=0)


class TimesheetEntryOut(BaseModel):
    id: int
    user_id: int
    project_id: int | None
    activity_id: int | None
    work_date: date
    minutes: int
    description: str | None


class TimesheetWeekOut(BaseModel):
    id: int
    user_id: int
    week_start: date
    status: str


class ProjectOut(BaseModel):
    id: int
    client_id: int
    name: str
    is_active: bool


class ClientOut(BaseModel):
    id: int
    name: str
    is_active: bool


class TimesheetEntryDeleteOut(BaseModel):
    status: str


class ToolErrorOut(BaseModel):
    code: str
    message: str
    http_status: int
    details: dict[str, object] | list[object] | str | None = None


class ToolResultBase(BaseModel):
    ok: bool
    error: ToolErrorOut | None = None


class TimesheetEntriesListResult(ToolResultBase):
    entries: list[TimesheetEntryOut] = Field(default_factory=list)


class TimesheetEntryResult(ToolResultBase):
    entry: TimesheetEntryOut | None = None


class TimesheetEntryDeleteResult(ToolResultBase):
    result: TimesheetEntryDeleteOut | None = None


class TimesheetWeekResult(ToolResultBase):
    week: TimesheetWeekOut | None = None


class ProjectsListResult(ToolResultBase):
    projects: list[ProjectOut] = Field(default_factory=list)


class ClientsListResult(ToolResultBase):
    clients: list[ClientOut] = Field(default_factory=list)
