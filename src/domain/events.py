from dataclasses import dataclass, field
from datetime import datetime, UTC
from uuid import UUID


@dataclass(frozen=True, kw_only=True)
class DomainEvent:
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True)
class UserRegistered(DomainEvent):
    user_id: UUID
    email: str


@dataclass(frozen=True)
class TaskCreated(DomainEvent):
    task_id: UUID
    user_id: UUID
    title: str


@dataclass(frozen=True)
class TaskCompleted(DomainEvent):
    task_id: UUID
    user_id: UUID


@dataclass(frozen=True)
class TaskDeleted(DomainEvent):
    task_id: UUID
    user_id: UUID
