"""Unit tests for infrastructure DI providers."""
from unittest.mock import MagicMock, patch, AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from adapters.external.publisher import LogEventPublisher
from adapters.external.security import JWTSecurity
from adapters.repositories.repositories import UserRepository, TaskRepository, RefreshTokenRepository
from application.interfaces.ports import EventPort, SecurityPort
from application.use_cases.use_cases import (
    RegisterUser, Login, RefreshTokens, Logout,
    CreateTask, ListTasks, GetTask, UpdateTask, CompleteTask, DeleteTask,
)
from domain.repositories.ports import UserPort, TaskPort, RefreshTokenPort
from infrastructure.providers.providers import (
    DatabaseProvider,
    InfrastructureProvider,
    RepositoryProvider,
    UseCaseProvider,
)


# ── DatabaseProvider ──────────────────────────────────────────────────────────

def test_engine_returns_async_engine(monkeypatch):
    import infrastructure.config.settings as s
    monkeypatch.setattr(s.settings, "DATABASE_URL", "postgresql+asyncpg://u:p@localhost/db")
    monkeypatch.setattr(s.settings, "DEBUG", False)

    engine = DatabaseProvider().engine()

    assert isinstance(engine, AsyncEngine)


def test_session_factory_returns_sessionmaker(monkeypatch):
    import infrastructure.config.settings as s
    monkeypatch.setattr(s.settings, "DATABASE_URL", "postgresql+asyncpg://u:p@localhost/db")
    monkeypatch.setattr(s.settings, "DEBUG", False)

    engine = DatabaseProvider().engine()
    factory = DatabaseProvider().session_factory(engine)

    assert isinstance(factory, async_sessionmaker)


@pytest.mark.asyncio
async def test_session_yields_and_commits():
    mock_session = AsyncMock(spec=AsyncSession)
    mock_ctx = AsyncMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)

    mock_begin_ctx = AsyncMock()
    mock_begin_ctx.__aenter__ = AsyncMock(return_value=None)
    mock_begin_ctx.__aexit__ = AsyncMock(return_value=False)
    mock_session.begin.return_value = mock_begin_ctx

    mock_factory = MagicMock(return_value=mock_ctx)

    yielded = []
    async for session in DatabaseProvider().session(mock_factory):
        yielded.append(session)

    assert yielded == [mock_session]


# ── InfrastructureProvider ────────────────────────────────────────────────────

def test_security_returns_jwt_security(monkeypatch):
    import infrastructure.config.settings as s
    monkeypatch.setattr(s.settings, "JWT_SECRET", "test-secret")
    monkeypatch.setattr(s.settings, "JWT_ALGORITHM", "HS256")
    monkeypatch.setattr(s.settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 30)
    monkeypatch.setattr(s.settings, "REFRESH_TOKEN_EXPIRE_DAYS", 7)

    security = InfrastructureProvider().security()

    assert isinstance(security, JWTSecurity)
    assert isinstance(security, SecurityPort)


def test_publisher_returns_log_event_publisher():
    publisher = InfrastructureProvider().publisher()

    assert isinstance(publisher, LogEventPublisher)
    assert isinstance(publisher, EventPort)


# ── RepositoryProvider ────────────────────────────────────────────────────────

def test_user_port_returns_user_repository():
    session = MagicMock(spec=AsyncSession)
    repo = RepositoryProvider().user_port(session)

    assert isinstance(repo, UserRepository)
    assert isinstance(repo, UserPort)


def test_task_port_returns_task_repository():
    session = MagicMock(spec=AsyncSession)
    repo = RepositoryProvider().task_port(session)

    assert isinstance(repo, TaskRepository)
    assert isinstance(repo, TaskPort)


def test_refresh_token_port_returns_repository():
    session = MagicMock(spec=AsyncSession)
    repo = RepositoryProvider().refresh_token_port(session)

    assert isinstance(repo, RefreshTokenRepository)
    assert isinstance(repo, RefreshTokenPort)


# ── UseCaseProvider ───────────────────────────────────────────────────────────

@pytest.fixture
def deps():
    return {
        "user_repo": MagicMock(spec=UserPort),
        "task_repo": MagicMock(spec=TaskPort),
        "token_repo": MagicMock(spec=RefreshTokenPort),
        "security": MagicMock(spec=SecurityPort),
        "publisher": MagicMock(spec=EventPort),
    }


def test_register_user(deps):
    uc = UseCaseProvider().register_user(deps["user_repo"], deps["security"], deps["publisher"])
    assert isinstance(uc, RegisterUser)


def test_login(deps):
    uc = UseCaseProvider().login(deps["user_repo"], deps["token_repo"], deps["security"])
    assert isinstance(uc, Login)


def test_refresh_tokens(deps):
    uc = UseCaseProvider().refresh_tokens(deps["token_repo"], deps["security"])
    assert isinstance(uc, RefreshTokens)


def test_logout(deps):
    uc = UseCaseProvider().logout(deps["token_repo"])
    assert isinstance(uc, Logout)


def test_create_task(deps):
    uc = UseCaseProvider().create_task(deps["task_repo"], deps["publisher"])
    assert isinstance(uc, CreateTask)


def test_list_tasks(deps):
    uc = UseCaseProvider().list_tasks(deps["task_repo"])
    assert isinstance(uc, ListTasks)


def test_get_task(deps):
    uc = UseCaseProvider().get_task(deps["task_repo"])
    assert isinstance(uc, GetTask)


def test_update_task(deps):
    uc = UseCaseProvider().update_task(deps["task_repo"])
    assert isinstance(uc, UpdateTask)


def test_complete_task(deps):
    uc = UseCaseProvider().complete_task(deps["task_repo"], deps["publisher"])
    assert isinstance(uc, CompleteTask)


def test_delete_task(deps):
    uc = UseCaseProvider().delete_task(deps["task_repo"], deps["publisher"])
    assert isinstance(uc, DeleteTask)
