"""Integration tests — SQLAlchemy repositories against a real PostgreSQL database."""
from datetime import datetime, timedelta, UTC
from uuid import uuid4

import pytest

from adapters.repositories.repositories import (
    RefreshTokenRepository,
    TaskRepository,
    UserRepository,
)
from domain.entities.models import Task, TaskPriority, TaskStatus, User
from domain.value_objects.email import Email, HashedPassword


# ── Helpers ───────────────────────────────────────────────────────────────────

def _user() -> User:
    return User.register(uuid4(), Email("alice@example.com"), HashedPassword("hashed"), "Alice")


def _task(user_id, **kwargs) -> Task:
    kwargs.setdefault("title", "Buy milk")
    return Task(task_id=uuid4(), user_id=user_id, **kwargs)


# ── UserRepository ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_user_save_and_find_by_id(db_session):
    repo = UserRepository(db_session)
    user = _user()

    await repo.save(user)
    await db_session.flush()

    found = await repo.find_by_id(user.id)
    assert found is not None
    assert found.id == user.id
    assert str(found.email) == "alice@example.com"
    assert found.full_name == "Alice"


@pytest.mark.asyncio
async def test_user_find_by_id_returns_none_when_missing(db_session):
    repo = UserRepository(db_session)
    result = await repo.find_by_id(uuid4())
    assert result is None


@pytest.mark.asyncio
async def test_user_find_by_email(db_session):
    repo = UserRepository(db_session)
    user = _user()
    await repo.save(user)
    await db_session.flush()

    found = await repo.find_by_email("alice@example.com")
    assert found is not None
    assert found.id == user.id


@pytest.mark.asyncio
async def test_user_find_by_email_returns_none_when_missing(db_session):
    repo = UserRepository(db_session)
    result = await repo.find_by_email("nobody@example.com")
    assert result is None


@pytest.mark.asyncio
async def test_user_save_is_idempotent(db_session):
    """Calling save twice (merge) should update in place, not duplicate."""
    repo = UserRepository(db_session)
    user = _user()
    await repo.save(user)
    await repo.save(user)
    await db_session.flush()

    found = await repo.find_by_email("alice@example.com")
    assert found is not None


# ── TaskRepository ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_task_save_and_find_by_id(db_session):
    user_repo = UserRepository(db_session)
    task_repo = TaskRepository(db_session)

    user = _user()
    await user_repo.save(user)
    task = _task(user.id, priority=TaskPriority.HIGH)
    await task_repo.save(task)
    await db_session.flush()

    found = await task_repo.find_by_id(task.id)
    assert found is not None
    assert found.id == task.id
    assert found.title == "Buy milk"
    assert found.priority == TaskPriority.HIGH


@pytest.mark.asyncio
async def test_task_find_by_id_returns_none_when_missing(db_session):
    repo = TaskRepository(db_session)
    assert await repo.find_by_id(uuid4()) is None


@pytest.mark.asyncio
async def test_task_find_all_by_user(db_session):
    user_repo = UserRepository(db_session)
    task_repo = TaskRepository(db_session)

    user = _user()
    await user_repo.save(user)
    await task_repo.save(_task(user.id, title="Task A"))
    await task_repo.save(_task(user.id, title="Task B"))
    await db_session.flush()

    tasks = await task_repo.find_all_by_user(user.id)
    assert len(tasks) == 2


@pytest.mark.asyncio
async def test_task_find_all_by_user_filters_by_status(db_session):
    user_repo = UserRepository(db_session)
    task_repo = TaskRepository(db_session)

    user = _user()
    await user_repo.save(user)

    pending = _task(user.id, title="Pending")
    done = _task(user.id, title="Done", status=TaskStatus.DONE)
    await task_repo.save(pending)
    await task_repo.save(done)
    await db_session.flush()

    results = await task_repo.find_all_by_user(user.id, status=TaskStatus.PENDING)
    assert len(results) == 1
    assert results[0].title == "Pending"


@pytest.mark.asyncio
async def test_task_find_all_by_user_filters_by_priority(db_session):
    user_repo = UserRepository(db_session)
    task_repo = TaskRepository(db_session)

    user = _user()
    await user_repo.save(user)
    await task_repo.save(_task(user.id, title="High", priority=TaskPriority.HIGH))
    await task_repo.save(_task(user.id, title="Low", priority=TaskPriority.LOW))
    await db_session.flush()

    results = await task_repo.find_all_by_user(user.id, priority=TaskPriority.HIGH)
    assert len(results) == 1
    assert results[0].title == "High"


@pytest.mark.asyncio
async def test_task_find_all_by_user_isolates_per_user(db_session):
    user_repo = UserRepository(db_session)
    task_repo = TaskRepository(db_session)

    alice = User.register(uuid4(), Email("alice2@example.com"), HashedPassword("h"), "Alice")
    bob = User.register(uuid4(), Email("bob@example.com"), HashedPassword("h"), "Bob")
    await user_repo.save(alice)
    await user_repo.save(bob)
    await task_repo.save(_task(alice.id, title="Alice task"))
    await db_session.flush()

    assert len(await task_repo.find_all_by_user(alice.id)) == 1
    assert len(await task_repo.find_all_by_user(bob.id)) == 0


@pytest.mark.asyncio
async def test_task_delete(db_session):
    user_repo = UserRepository(db_session)
    task_repo = TaskRepository(db_session)

    user = _user()
    await user_repo.save(user)
    task = _task(user.id)
    await task_repo.save(task)
    await db_session.flush()

    await task_repo.delete(task.id)
    await db_session.flush()

    assert await task_repo.find_by_id(task.id) is None


# ── RefreshTokenRepository ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_token_save_and_find(db_session):
    user_repo = UserRepository(db_session)
    token_repo = RefreshTokenRepository(db_session)

    user = _user()
    await user_repo.save(user)
    await db_session.flush()

    expires_at = datetime.now(UTC) + timedelta(days=7)
    await token_repo.save(user.id, "hash123", expires_at)
    await db_session.flush()

    record = await token_repo.find("hash123")
    assert record is not None
    assert record["user_id"] == str(user.id)


@pytest.mark.asyncio
async def test_token_find_returns_none_when_missing(db_session):
    repo = RefreshTokenRepository(db_session)
    assert await repo.find("nonexistent_hash") is None


@pytest.mark.asyncio
async def test_token_find_returns_none_when_expired(db_session):
    user_repo = UserRepository(db_session)
    token_repo = RefreshTokenRepository(db_session)

    user = _user()
    await user_repo.save(user)
    await db_session.flush()

    expires_at = datetime.now(UTC) - timedelta(seconds=1)  # already expired
    await token_repo.save(user.id, "expired_hash", expires_at)
    await db_session.flush()

    result = await token_repo.find("expired_hash")
    assert result is None


@pytest.mark.asyncio
async def test_token_revoke(db_session):
    user_repo = UserRepository(db_session)
    token_repo = RefreshTokenRepository(db_session)

    user = _user()
    await user_repo.save(user)
    await db_session.flush()

    expires = datetime.now(UTC) + timedelta(days=1)
    await token_repo.save(user.id, "to_revoke", expires)
    await db_session.flush()

    await token_repo.revoke("to_revoke")
    await db_session.flush()

    assert await token_repo.find("to_revoke") is None


@pytest.mark.asyncio
async def test_token_revoke_noop_when_missing(db_session):
    """revoke() on a non-existent token must not raise."""
    repo = RefreshTokenRepository(db_session)
    await repo.revoke("ghost_hash")  # should not raise


@pytest.mark.asyncio
async def test_token_revoke_all_for_user(db_session):
    user_repo = UserRepository(db_session)
    token_repo = RefreshTokenRepository(db_session)

    user = _user()
    await user_repo.save(user)
    await db_session.flush()

    expires = datetime.now(UTC) + timedelta(days=1)
    await token_repo.save(user.id, "hash_a", expires)
    await token_repo.save(user.id, "hash_b", expires)
    await db_session.flush()

    await token_repo.revoke_all_for_user(user.id)
    await db_session.flush()

    assert await token_repo.find("hash_a") is None
    assert await token_repo.find("hash_b") is None
