from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from domain.entities.models import TaskPriority, TaskStatus


# ── User ──────────────────────────────────────────────────────────────────────

class RegisterUserInput(BaseModel):
    email: str
    password: str
    full_name: str


class UserOutput(BaseModel):
    id: UUID
    email: str
    full_name: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── Auth ──────────────────────────────────────────────────────────────────────

class LoginInput(BaseModel):
    email: str
    password: str


class TokenOutput(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshInput(BaseModel):
    refresh_token: str


# ── Task ──────────────────────────────────────────────────────────────────────

class CreateTaskInput(BaseModel):
    title: str
    description: str = ""
    priority: TaskPriority = TaskPriority.MEDIUM


class UpdateTaskInput(BaseModel):
    title: str | None = None
    description: str | None = None
    priority: TaskPriority | None = None


class TaskFilterInput(BaseModel):
    status: TaskStatus | None = None


class TaskOutput(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
