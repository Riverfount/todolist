from uuid import uuid4, UUID

from application.interfaces.ports import EventPort, SecurityPort
from application.schemas.schemas import (
    RegisterUserInput, UserOutput,
    LoginInput, TokenOutput, RefreshInput,
    CreateTaskInput, UpdateTaskInput, TaskFilterInput, TaskOutput,
)
from domain.entities.models import User, Task
from domain.exceptions import (
    EmailAlreadyTaken, InvalidCredentials, UserNotFound,
    TaskNotFound, TaskAccessDenied, RefreshTokenNotFound,
)
from domain.repositories.ports import UserPort, TaskPort, RefreshTokenPort
from domain.value_objects.email import Email, HashedPassword


# ── User ──────────────────────────────────────────────────────────────────────

class RegisterUser:
    def __init__(
        self,
        user_repo: UserPort,
        security: SecurityPort,
        publisher: EventPort,
    ) -> None:
        self._users = user_repo
        self._security = security
        self._publisher = publisher

    async def execute(self, data: RegisterUserInput) -> UserOutput:
        existing = await self._users.find_by_email(data.email.lower())
        if existing:
            raise EmailAlreadyTaken(data.email)

        hashed = self._security.hash_password(data.password)
        user = User.register(
            user_id=uuid4(),
            email=Email(data.email),
            hashed_password=HashedPassword(hashed),
            full_name=data.full_name,
        )
        await self._users.save(user)

        for event in user.collect_events():
            await self._publisher.publish(event)

        return _user_to_output(user)


# ── Auth ──────────────────────────────────────────────────────────────────────

class Login:
    def __init__(
        self,
        user_repo: UserPort,
        token_repo: RefreshTokenPort,
        security: SecurityPort,
    ) -> None:
        self._users = user_repo
        self._tokens = token_repo
        self._security = security

    async def execute(self, data: LoginInput) -> TokenOutput:
        user = await self._users.find_by_email(data.email.lower())
        if not user:
            raise InvalidCredentials()
        if not self._security.verify_password(data.password, str(user.hashed_password)):
            raise InvalidCredentials()

        access = self._security.create_access_token(user.id)
        raw_refresh, token_hash, expires_at = self._security.create_refresh_token(user.id)
        await self._tokens.save(user.id, token_hash, expires_at)

        return TokenOutput(access_token=access, refresh_token=raw_refresh)


class RefreshTokens:
    def __init__(
        self,
        token_repo: RefreshTokenPort,
        security: SecurityPort,
    ) -> None:
        self._tokens = token_repo
        self._security = security

    async def execute(self, data: RefreshInput) -> TokenOutput:
        import hashlib
        token_hash = hashlib.sha256(data.refresh_token.encode()).hexdigest()
        record = await self._tokens.find(token_hash)
        if not record:
            raise RefreshTokenNotFound()

        await self._tokens.revoke(token_hash)
        user_id = UUID(record["user_id"])

        access = self._security.create_access_token(user_id)
        raw_refresh, new_hash, expires_at = self._security.create_refresh_token(user_id)
        await self._tokens.save(user_id, new_hash, expires_at)

        return TokenOutput(access_token=access, refresh_token=raw_refresh)


class Logout:
    def __init__(self, token_repo: RefreshTokenPort) -> None:
        self._tokens = token_repo

    async def execute(self, data: RefreshInput) -> None:
        import hashlib
        token_hash = hashlib.sha256(data.refresh_token.encode()).hexdigest()
        record = await self._tokens.find(token_hash)
        if not record:
            raise RefreshTokenNotFound()
        await self._tokens.revoke(token_hash)


# ── Task ──────────────────────────────────────────────────────────────────────

class CreateTask:
    def __init__(
        self,
        task_repo: TaskPort,
        publisher: EventPort,
    ) -> None:
        self._tasks = task_repo
        self._publisher = publisher

    async def execute(self, user_id: UUID, data: CreateTaskInput) -> TaskOutput:
        task = Task(
            task_id=uuid4(),
            user_id=user_id,
            title=data.title,
            description=data.description,
            priority=data.priority,
        )
        await self._tasks.save(task)

        for event in task.collect_events():
            await self._publisher.publish(event)

        return _task_to_output(task)


class ListTasks:
    def __init__(self, task_repo: TaskPort) -> None:
        self._tasks = task_repo

    async def execute(self, user_id: UUID, filters: TaskFilterInput) -> list[TaskOutput]:
        tasks = await self._tasks.find_all_by_user(
            user_id,
            status=filters.status,
        )
        return [_task_to_output(t) for t in tasks]


class GetTask:
    def __init__(self, task_repo: TaskPort) -> None:
        self._tasks = task_repo

    async def execute(self, user_id: UUID, task_id: UUID) -> TaskOutput:
        task = await self._tasks.find_by_id(task_id)
        if not task:
            raise TaskNotFound(task_id)
        if not task.belongs_to(user_id):
            raise TaskAccessDenied(task_id)
        return _task_to_output(task)


class UpdateTask:
    def __init__(self, task_repo: TaskPort) -> None:
        self._tasks = task_repo

    async def execute(self, user_id: UUID, task_id: UUID, data: UpdateTaskInput) -> TaskOutput:
        task = await self._tasks.find_by_id(task_id)
        if not task:
            raise TaskNotFound(task_id)
        if not task.belongs_to(user_id):
            raise TaskAccessDenied(task_id)

        task.update(
            title=data.title,
            description=data.description,
            priority=data.priority,
        )
        await self._tasks.save(task)
        return _task_to_output(task)


class CompleteTask:
    def __init__(self, task_repo: TaskPort, publisher: EventPort) -> None:
        self._tasks = task_repo
        self._publisher = publisher

    async def execute(self, user_id: UUID, task_id: UUID) -> TaskOutput:
        task = await self._tasks.find_by_id(task_id)
        if not task:
            raise TaskNotFound(task_id)
        if not task.belongs_to(user_id):
            raise TaskAccessDenied(task_id)

        task.complete()
        await self._tasks.save(task)

        for event in task.collect_events():
            await self._publisher.publish(event)

        return _task_to_output(task)


class DeleteTask:
    def __init__(self, task_repo: TaskPort, publisher: EventPort) -> None:
        self._tasks = task_repo
        self._publisher = publisher

    async def execute(self, user_id: UUID, task_id: UUID) -> None:
        task = await self._tasks.find_by_id(task_id)
        if not task:
            raise TaskNotFound(task_id)
        if not task.belongs_to(user_id):
            raise TaskAccessDenied(task_id)

        task.mark_deleted()
        await self._tasks.delete(task_id)

        for event in task.collect_events():
            await self._publisher.publish(event)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _user_to_output(user: User) -> UserOutput:
    return UserOutput(
        id=user.id,
        email=str(user.email),
        full_name=user.full_name,
        created_at=user.created_at,
    )


def _task_to_output(task: Task) -> TaskOutput:
    return TaskOutput(
        id=task.id,
        user_id=task.user_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )
