from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from domain.events import DomainEvent


class EventPort(ABC):
    @abstractmethod
    async def publish(self, event: DomainEvent) -> None: ...


class SecurityPort(ABC):
    """Abstracts password hashing and JWT operations."""

    @abstractmethod
    def hash_password(self, plain: str) -> str: ...

    @abstractmethod
    def verify_password(self, plain: str, hashed: str) -> bool: ...

    @abstractmethod
    def create_access_token(self, user_id: UUID) -> str: ...

    @abstractmethod
    def create_refresh_token(self, user_id: UUID) -> tuple[str, str, datetime]:
        """Returns (raw_token, token_hash, expires_at)."""
        ...

    @abstractmethod
    def decode_token(self, token: str) -> dict: ...
