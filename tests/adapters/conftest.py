"""Shared fixtures for HTTP integration tests."""
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from dishka import Provider, Scope, make_async_container, provide
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from adapters.api.exception_handlers import register_exception_handlers
from adapters.api.v1.dependencies import get_current_user_id
from adapters.api.v1.routers import auth, tasks, users
from application.interfaces.ports import SecurityPort
from application.use_cases.use_cases import (
    CompleteTask,
    CreateTask,
    DeleteTask,
    GetTask,
    ListTasks,
    Login,
    Logout,
    RefreshTokens,
    RegisterUser,
    UpdateTask,
)

# Fixed user ID injected by the auth override in all protected routes
AUTHED_USER_ID: UUID = uuid4()


# ── Mock namespace ────────────────────────────────────────────────────────────

@pytest.fixture
def uc():
    """All use-case mocks in a single namespace (execute = AsyncMock)."""
    def _uc(cls):
        mock = AsyncMock(spec=cls)
        mock.execute = AsyncMock()
        return mock

    return SimpleNamespace(
        register_user=_uc(RegisterUser),
        login=_uc(Login),
        refresh_tokens=_uc(RefreshTokens),
        logout=_uc(Logout),
        create_task=_uc(CreateTask),
        list_tasks=_uc(ListTasks),
        get_task=_uc(GetTask),
        update_task=_uc(UpdateTask),
        complete_task=_uc(CompleteTask),
        delete_task=_uc(DeleteTask),
    )


# ── Dishka test provider factory ──────────────────────────────────────────────

def _make_provider(m: SimpleNamespace) -> Provider:
    """Build a Dishka Provider that serves mock use-case instances."""

    class _TestProvider(Provider):
        scope = Scope.APP

        @provide
        def _register_user(self) -> RegisterUser:
            return m.register_user

        @provide
        def _login(self) -> Login:
            return m.login

        @provide
        def _refresh_tokens(self) -> RefreshTokens:
            return m.refresh_tokens

        @provide
        def _logout(self) -> Logout:
            return m.logout

        @provide
        def _create_task(self) -> CreateTask:
            return m.create_task

        @provide
        def _list_tasks(self) -> ListTasks:
            return m.list_tasks

        @provide
        def _get_task(self) -> GetTask:
            return m.get_task

        @provide
        def _update_task(self) -> UpdateTask:
            return m.update_task

        @provide
        def _complete_task(self) -> CompleteTask:
            return m.complete_task

        @provide
        def _delete_task(self) -> DeleteTask:
            return m.delete_task

    return _TestProvider()


# ── App + client fixture ──────────────────────────────────────────────────────

@pytest.fixture
async def client(uc):
    """Async HTTP client wired to a test FastAPI app with mocked use cases."""
    container = make_async_container(_make_provider(uc))

    app = FastAPI()
    setup_dishka(container, app)
    register_exception_handlers(app)

    prefix = "/api/v1"
    app.include_router(users.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(tasks.router, prefix=prefix)

    # Bypass JWT auth — all requests are authenticated as AUTHED_USER_ID
    app.dependency_overrides[get_current_user_id] = lambda: AUTHED_USER_ID

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac
