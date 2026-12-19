from datetime import date
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TaskStatus(str, Enum):
    TODO = "To Do"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    BLOCKED = "Blocked"


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    project_id: str | None = Field(default=None, min_length=1, max_length=24)
    assigned_user_id: str | None = Field(default=None, min_length=1, max_length=24)
    notes: str | None = Field(default=None, max_length=10000)
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.TODO
    due_date: date | None = None

    @field_validator("priority", mode="before")
    @classmethod
    def accept_legacy_priority(cls, value):
        if isinstance(value, str):
            return {
                "low": TaskPriority.LOW.value,
                "medium": TaskPriority.MEDIUM.value,
                "high": TaskPriority.HIGH.value,
                "critical": TaskPriority.CRITICAL.value,
            }.get(value.lower(), value)
        return value

    @field_validator("status", mode="before")
    @classmethod
    def accept_legacy_status(cls, value):
        if isinstance(value, str):
            return {
                "todo": TaskStatus.TODO.value,
                "doing": TaskStatus.IN_PROGRESS.value,
                "done": TaskStatus.COMPLETED.value,
            }.get(value.lower(), value)
        return value


class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    project_id: str | None = Field(default=None, min_length=1, max_length=24)
    assigned_user_id: str | None = Field(default=None, min_length=1, max_length=24)
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: date | None = None

    @field_validator("priority", mode="before")
    @classmethod
    def accept_legacy_priority(cls, value):
        if isinstance(value, str):
            return {
                "low": TaskPriority.LOW.value,
                "medium": TaskPriority.MEDIUM.value,
                "high": TaskPriority.HIGH.value,
                "critical": TaskPriority.CRITICAL.value,
            }.get(value.lower(), value)
        return value

    @field_validator("status", mode="before")
    @classmethod
    def accept_legacy_status(cls, value):
        if isinstance(value, str):
            return {
                "todo": TaskStatus.TODO.value,
                "doing": TaskStatus.IN_PROGRESS.value,
                "done": TaskStatus.COMPLETED.value,
            }.get(value.lower(), value)
        return value


class TaskRead(BaseModel):
    id: str
    title: str
    description: str
    project_id: str
    project_name: str | None = None
    assigned_user_id: str | None
    created_by: str
    priority: TaskPriority
    status: TaskStatus
    due_date: date | None
    created_at: str
