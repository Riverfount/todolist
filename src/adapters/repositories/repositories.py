from datetime import datetime, UTC
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.repositories.mapper import UserMapper, TaskMapper
from domain.entities.models import User, Task
from domain.repositories.ports import UserPort, TaskPort, RefreshTokenPort
from infrastructure.database.models.orm import UserModel, TaskModel, RefreshTokenModel


class UserRepository(UserPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, user_id: UUID) -> User | None:
        row = await self._session.get(UserModel, user_id)
        return UserMapper.to_entity(row) if row else None

    async def find_by_email(self, email: str) -> User | None:
        result = await self._session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        row = result.scalar_one_or_none()
        return UserMapper.to_entity(row) if row else None

    async def save(self, user: User) -> None:
        model = UserMapper.to_model(user)
        await self._session.merge(model)


class TaskRepository(TaskPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, task_id: UUID) -> Task | None:
        row = await self._session.get(TaskModel, task_id)
        return TaskMapper.to_entity(row) if row else None

    async def find_all_by_user(
        self,
        user_id: UUID,
        status: str | None = None,
        priority: str | None = None,
    ) -> list[Task]:
        stmt = select(TaskModel).where(TaskModel.user_id == user_id)
        if status:
            stmt = stmt.where(TaskModel.status == status)
        if priority:
            stmt = stmt.where(TaskModel.priority == priority)
        stmt = stmt.order_by(TaskModel.created_at.desc())

        result = await self._session.execute(stmt)
        return [TaskMapper.to_entity(row) for row in result.scalars().all()]

    async def save(self, task: Task) -> None:
        model = TaskMapper.to_model(task)
        await self._session.merge(model)

    async def delete(self, task_id: UUID) -> None:
        await self._session.execute(
            delete(TaskModel).where(TaskModel.id == task_id)
        )


class RefreshTokenRepository(RefreshTokenPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, user_id: UUID, token_hash: str, expires_at: datetime) -> None:
        model = RefreshTokenModel(
            token_hash=token_hash,
            user_id=user_id,
            expires_at=expires_at,
        )
        self._session.add(model)

    async def find(self, token_hash: str) -> dict | None:
        row = await self._session.get(RefreshTokenModel, token_hash)
        if not row:
            return None
        if row.expires_at.replace(tzinfo=UTC) < datetime.now(UTC):
            await self._session.delete(row)
            return None
        return {"user_id": str(row.user_id), "expires_at": row.expires_at}

    async def revoke(self, token_hash: str) -> None:
        row = await self._session.get(RefreshTokenModel, token_hash)
        if row:
            await self._session.delete(row)

    async def revoke_all_for_user(self, user_id: UUID) -> None:
        await self._session.execute(
            delete(RefreshTokenModel).where(RefreshTokenModel.user_id == user_id)
        )
