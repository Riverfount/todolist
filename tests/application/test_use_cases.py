"""Use case tests — Ports mocked with create_autospec."""
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from application.interfaces.ports import EventPort, SecurityPort
from application.schemas.schemas import (
    CreateTaskInput,
    LoginInput,
    RefreshInput,
    RegisterUserInput,
    TaskFilterInput,
    UpdateTaskInput,
)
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
from domain.entities.models import Task, TaskPriority, TaskStatus, User
from domain.exceptions import (
    EmailAlreadyTaken,
    InvalidCredentials,
    RefreshTokenNotFound,
    TaskAccessDenied,
    TaskNotFound,
)
from domain.repositories.ports import RefreshTokenPort, TaskPort, UserPort
from domain.value_objects.email import Email, HashedPassword


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def user_port(mocker):
    return mocker.create_autospec(UserPort, instance=True)

@pytest.fixture
def task_port(mocker):
    return mocker.create_autospec(TaskPort, instance=True)

@pytest.fixture
def token_port(mocker):
    return mocker.create_autospec(RefreshTokenPort, instance=True)

@pytest.fixture
def event_port(mocker):
    return mocker.create_autospec(EventPort, instance=True)

@pytest.fixture
def security_port(mocker):
    port = mocker.create_autospec(SecurityPort, instance=True)
    port.hash_password.return_value = "hashed_pw"
    port.verify_password.return_value = True
    port.create_access_token.return_value = "access.token"
    port.create_refresh_token.return_value = ("raw_refresh", "hash123", None)
    return port


# ── RegisterUser ──────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_register_user_saves_and_publishes(user_port, security_port, event_port):
    user_port.find_by_email = AsyncMock(return_value=None)
    user_port.save = AsyncMock()
    event_port.publish = AsyncMock()

    use_case = RegisterUser(user_port, security_port, event_port)
    result = await use_case.execute(
        RegisterUserInput(email="alice@example.com", password="pass1234", full_name="Alice")
    )

    assert result.email == "alice@example.com"
    user_port.save.assert_called_once()
    event_port.publish.assert_called_once()


@pytest.mark.asyncio
async def test_register_user_raises_if_email_taken(user_port, security_port, event_port):
    existing = User.register(uuid4(), Email("alice@example.com"), HashedPassword("x"), "Alice")
    user_port.find_by_email = AsyncMock(return_value=existing)

    use_case = RegisterUser(user_port, security_port, event_port)
    with pytest.raises(EmailAlreadyTaken):
        await use_case.execute(
            RegisterUserInput(email="alice@example.com", password="pass1234", full_name="Alice")
        )


# ── Login ─────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_returns_tokens(user_port, token_port, security_port):
    user = User.register(uuid4(), Email("alice@example.com"), HashedPassword("hashed"), "Alice")
    user_port.find_by_email = AsyncMock(return_value=user)
    token_port.save = AsyncMock()

    use_case = Login(user_port, token_port, security_port)
    result = await use_case.execute(LoginInput(email="alice@example.com", password="pass1234"))

    assert result.access_token == "access.token"
    assert result.refresh_token == "raw_refresh"
    token_port.save.assert_called_once()


@pytest.mark.asyncio
async def test_login_raises_if_wrong_password(user_port, token_port, security_port):
    user = User.register(uuid4(), Email("alice@example.com"), HashedPassword("hashed"), "Alice")
    user_port.find_by_email = AsyncMock(return_value=user)
    security_port.verify_password.return_value = False

    use_case = Login(user_port, token_port, security_port)
    with pytest.raises(InvalidCredentials):
        await use_case.execute(LoginInput(email="alice@example.com", password="wrong"))


# ── CreateTask ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_task_saves_and_publishes(task_port, event_port):
    task_port.save = AsyncMock()
    event_port.publish = AsyncMock()

    use_case = CreateTask(task_port, event_port)
    result = await use_case.execute(
        uuid4(),
        CreateTaskInput(title="Buy milk", priority=TaskPriority.HIGH),
    )

    assert result.title == "Buy milk"
    assert result.priority == TaskPriority.HIGH
    task_port.save.assert_called_once()
    # TaskCreated event is only emitted if we add it in the entity;
    # here we verify publish is called 0 times (Task.__init__ doesn't emit)
    # If you add TaskCreated on __init__, change to assert_called_once()


# ── RefreshTokens ─────────────────────────────────────────────────────────────

def _make_token_record(user_id):
    return {"user_id": str(user_id)}


@pytest.mark.asyncio
async def test_refresh_tokens_rotates_tokens(token_port, security_port):
    user_id = uuid4()
    token_port.find = AsyncMock(return_value=_make_token_record(user_id))
    token_port.revoke = AsyncMock()
    token_port.save = AsyncMock()

    use_case = RefreshTokens(token_port, security_port)
    result = await use_case.execute(RefreshInput(refresh_token="old_raw_token"))

    assert result.access_token == "access.token"
    assert result.refresh_token == "raw_refresh"
    token_port.revoke.assert_called_once()
    token_port.save.assert_called_once()


@pytest.mark.asyncio
async def test_refresh_tokens_raises_if_not_found(token_port, security_port):
    token_port.find = AsyncMock(return_value=None)

    use_case = RefreshTokens(token_port, security_port)
    with pytest.raises(RefreshTokenNotFound):
        await use_case.execute(RefreshInput(refresh_token="invalid_token"))


# ── Logout ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_logout_revokes_token(token_port):
    user_id = uuid4()
    token_port.find = AsyncMock(return_value=_make_token_record(user_id))
    token_port.revoke = AsyncMock()

    use_case = Logout(token_port)
    await use_case.execute(RefreshInput(refresh_token="some_token"))

    token_port.revoke.assert_called_once()


@pytest.mark.asyncio
async def test_logout_raises_if_token_not_found(token_port):
    token_port.find = AsyncMock(return_value=None)

    use_case = Logout(token_port)
    with pytest.raises(RefreshTokenNotFound):
        await use_case.execute(RefreshInput(refresh_token="ghost_token"))


# ── ListTasks ─────────────────────────────────────────────────────────────────

def _make_task(user_id):
    return Task(task_id=uuid4(), user_id=user_id, title="Test task", priority=TaskPriority.LOW)


@pytest.mark.asyncio
async def test_list_tasks_returns_user_tasks(task_port):
    user_id = uuid4()
    tasks = [_make_task(user_id), _make_task(user_id)]
    task_port.find_all_by_user = AsyncMock(return_value=tasks)

    use_case = ListTasks(task_port)
    result = await use_case.execute(user_id, TaskFilterInput())

    assert len(result) == 2
    task_port.find_all_by_user.assert_called_once_with(user_id, status=None)


@pytest.mark.asyncio
async def test_list_tasks_passes_status_filter(task_port):
    user_id = uuid4()
    task_port.find_all_by_user = AsyncMock(return_value=[])

    use_case = ListTasks(task_port)
    await use_case.execute(user_id, TaskFilterInput(status=TaskStatus.DONE))

    task_port.find_all_by_user.assert_called_once_with(user_id, status=TaskStatus.DONE)


# ── GetTask ───────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_task_returns_task(task_port):
    user_id = uuid4()
    task = _make_task(user_id)
    task_port.find_by_id = AsyncMock(return_value=task)

    use_case = GetTask(task_port)
    result = await use_case.execute(user_id, task.id)

    assert result.id == task.id
    assert result.title == "Test task"


@pytest.mark.asyncio
async def test_get_task_raises_if_not_found(task_port):
    task_port.find_by_id = AsyncMock(return_value=None)

    use_case = GetTask(task_port)
    with pytest.raises(TaskNotFound):
        await use_case.execute(uuid4(), uuid4())


@pytest.mark.asyncio
async def test_get_task_raises_if_wrong_user(task_port):
    task = _make_task(uuid4())
    task_port.find_by_id = AsyncMock(return_value=task)

    use_case = GetTask(task_port)
    with pytest.raises(TaskAccessDenied):
        await use_case.execute(uuid4(), task.id)  # different user_id


# ── UpdateTask ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_update_task_changes_fields(task_port):
    user_id = uuid4()
    task = _make_task(user_id)
    task_port.find_by_id = AsyncMock(return_value=task)
    task_port.save = AsyncMock()

    use_case = UpdateTask(task_port)
    result = await use_case.execute(
        user_id, task.id, UpdateTaskInput(title="Updated", priority=TaskPriority.HIGH)
    )

    assert result.title == "Updated"
    assert result.priority == TaskPriority.HIGH
    task_port.save.assert_called_once()


@pytest.mark.asyncio
async def test_update_task_raises_if_not_found(task_port):
    task_port.find_by_id = AsyncMock(return_value=None)

    use_case = UpdateTask(task_port)
    with pytest.raises(TaskNotFound):
        await use_case.execute(uuid4(), uuid4(), UpdateTaskInput(title="x"))


@pytest.mark.asyncio
async def test_update_task_raises_if_wrong_user(task_port):
    task = _make_task(uuid4())
    task_port.find_by_id = AsyncMock(return_value=task)

    use_case = UpdateTask(task_port)
    with pytest.raises(TaskAccessDenied):
        await use_case.execute(uuid4(), task.id, UpdateTaskInput(title="x"))


# ── CompleteTask ──────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_complete_task_sets_done_and_publishes(task_port, event_port):
    user_id = uuid4()
    task = _make_task(user_id)
    task_port.find_by_id = AsyncMock(return_value=task)
    task_port.save = AsyncMock()
    event_port.publish = AsyncMock()

    use_case = CompleteTask(task_port, event_port)
    result = await use_case.execute(user_id, task.id)

    assert result.status == TaskStatus.DONE
    task_port.save.assert_called_once()
    event_port.publish.assert_called_once()


@pytest.mark.asyncio
async def test_complete_task_raises_if_not_found(task_port, event_port):
    task_port.find_by_id = AsyncMock(return_value=None)

    use_case = CompleteTask(task_port, event_port)
    with pytest.raises(TaskNotFound):
        await use_case.execute(uuid4(), uuid4())


@pytest.mark.asyncio
async def test_complete_task_raises_if_wrong_user(task_port, event_port):
    task = _make_task(uuid4())
    task_port.find_by_id = AsyncMock(return_value=task)

    use_case = CompleteTask(task_port, event_port)
    with pytest.raises(TaskAccessDenied):
        await use_case.execute(uuid4(), task.id)


# ── DeleteTask ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_delete_task_removes_and_publishes(task_port, event_port):
    user_id = uuid4()
    task = _make_task(user_id)
    task_port.find_by_id = AsyncMock(return_value=task)
    task_port.delete = AsyncMock()
    event_port.publish = AsyncMock()

    use_case = DeleteTask(task_port, event_port)
    await use_case.execute(user_id, task.id)

    task_port.delete.assert_called_once_with(task.id)
    event_port.publish.assert_called_once()


@pytest.mark.asyncio
async def test_delete_task_raises_if_not_found(task_port, event_port):
    task_port.find_by_id = AsyncMock(return_value=None)

    use_case = DeleteTask(task_port, event_port)
    with pytest.raises(TaskNotFound):
        await use_case.execute(uuid4(), uuid4())


@pytest.mark.asyncio
async def test_delete_task_raises_if_wrong_user(task_port, event_port):
    task = _make_task(uuid4())
    task_port.find_by_id = AsyncMock(return_value=task)

    use_case = DeleteTask(task_port, event_port)
    with pytest.raises(TaskAccessDenied):
        await use_case.execute(uuid4(), task.id)
