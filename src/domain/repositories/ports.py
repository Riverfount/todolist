from abc import ABC, abstractmethod
from uuid import UUID

from domain.entities.models import User, Task


class UserPort(ABC):
    @abstractmethod
    async def find_by_id(self, user_id: UUID) -> User | None: ...

    @abstractmethod
    async def find_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def save(self, user: User) -> None: ...


class TaskPort(ABC):
    @abstractmethod
    async def find_by_id(self, task_id: UUID) -> Task | None: ...

    @abstractmethod
    async def find_all_by_user(
        self,
        user_id: UUID,
        status: str | None = None,
    ) -> list[Task]: ...

    @abstractmethod
    async def save(self, task: Task) -> None: ...

    @abstractmethod
    async def delete(self, task_id: UUID) -> None: ...


class RefreshTokenPort(ABC):
    @abstractmethod
    async def save(self, user_id: UUID, token_hash: str, expires_at: object) -> None: ...

    @abstractmethod
    async def find(self, token_hash: str) -> dict | None: ...

    @abstractmethod
    async def revoke(self, token_hash: str) -> None: ...

    @abstractmethod
    async def revoke_all_for_user(self, user_id: UUID) -> None: ...
