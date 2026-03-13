from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, ConfigDict

from domain.entities.models import TaskPriority, TaskStatus


# ── User ──────────────────────────────────────────────────────────────────────

class RegisterUserRequest(BaseModel):
    email: EmailStr = Field(examples=["alice@example.com"])
    password: str = Field(min_length=8, examples=["s3cur3P@ss"])
    full_name: str = Field(min_length=2, max_length=200, examples=["Alice Silva"])


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── Auth ──────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: EmailStr = Field(examples=["alice@example.com"])
    password: str = Field(examples=["s3cur3P@ss"])


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


# ── Task ──────────────────────────────────────────────────────────────────────

class CreateTaskRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300, examples=["Buy groceries"])
    description: str = Field(default="", max_length=2000, examples=["Milk, eggs, bread"])
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, examples=["medium"])


class UpdateTaskRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=2000)
    priority: TaskPriority | None = Field(default=None)


class TaskResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
