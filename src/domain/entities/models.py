from __future__ import annotations
from datetime import datetime, UTC
from enum import StrEnum
from uuid import UUID

from domain.events import DomainEvent, UserRegistered, TaskCompleted, TaskDeleted
from domain.value_objects.email import Email, HashedPassword


# ── User ──────────────────────────────────────────────────────────────────────

class User:
    def __init__(
        self,
        user_id: UUID,
        email: Email,
        hashed_password: HashedPassword,
        full_name: str,
        created_at: datetime | None = None,
    ) -> None:
        self._id = user_id
        self._email = email
        self._hashed_password = hashed_password
        self._full_name = full_name
        self._created_at = created_at or datetime.now(UTC)
        self._events: list[DomainEvent] = []

    # ── identity ──────────────────────────────────────────────────────────────
    @property
    def id(self) -> UUID:
        return self._id

    @property
    def email(self) -> Email:
        return self._email

    @property
    def hashed_password(self) -> HashedPassword:
        return self._hashed_password

    @property
    def full_name(self) -> str:
        return self._full_name

    @property
    def created_at(self) -> datetime:
        return self._created_at

    # ── behaviour ─────────────────────────────────────────────────────────────
    @classmethod
    def register(
        cls,
        user_id: UUID,
        email: Email,
        hashed_password: HashedPassword,
        full_name: str,
    ) -> "User":
        user = cls(user_id, email, hashed_password, full_name)
        user._events.append(UserRegistered(user_id=user_id, email=str(email)))
        return user

    # ── event collection ──────────────────────────────────────────────────────
    def collect_events(self) -> list[DomainEvent]:
        events, self._events = self._events, []
        return events


# ── Task ──────────────────────────────────────────────────────────────────────

class TaskStatus(StrEnum):
    PENDING = "pending"
    DONE = "done"


class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Task:
    def __init__(
        self,
        task_id: UUID,
        user_id: UUID,
        title: str,
        description: str = "",
        status: TaskStatus = TaskStatus.PENDING,
        priority: TaskPriority = TaskPriority.MEDIUM,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self._id = task_id
        self._user_id = user_id
        self._title = title
        self._description = description
        self._status = status
        self._priority = priority
        self._created_at = created_at or datetime.now(UTC)
        self._updated_at = updated_at or datetime.now(UTC)
        self._events: list[DomainEvent] = []

    # ── properties ────────────────────────────────────────────────────────────
    @property
    def id(self) -> UUID:
        return self._id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def description(self) -> str:
        return self._description

    @property
    def status(self) -> TaskStatus:
        return self._status

    @property
    def priority(self) -> TaskPriority:
        return self._priority

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    # ── behaviour ─────────────────────────────────────────────────────────────
    def update(
        self,
        title: str | None = None,
        description: str | None = None,
        priority: TaskPriority | None = None,
    ) -> None:
        from domain.exceptions import TaskAlreadyCompleted
        if self._status == TaskStatus.DONE:
            raise TaskAlreadyCompleted(self._id)
        if title is not None:
            self._title = title
        if description is not None:
            self._description = description
        if priority is not None:
            self._priority = priority
        self._updated_at = datetime.now(UTC)

    def complete(self) -> None:
        from domain.exceptions import TaskAlreadyCompleted
        if self._status == TaskStatus.DONE:
            raise TaskAlreadyCompleted(self._id)
        self._status = TaskStatus.DONE
        self._updated_at = datetime.now(UTC)
        self._events.append(TaskCompleted(task_id=self._id, user_id=self._user_id))

    def mark_deleted(self) -> None:
        self._events.append(TaskDeleted(task_id=self._id, user_id=self._user_id))

    def belongs_to(self, user_id: UUID) -> bool:
        return self._user_id == user_id

    # ── event collection ──────────────────────────────────────────────────────
    def collect_events(self) -> list[DomainEvent]:
        events, self._events = self._events, []
        return events
