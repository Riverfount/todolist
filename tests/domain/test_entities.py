"""Tests for domain entities — zero mocks, pure Python."""
import pytest
from uuid import uuid4

from domain.entities.models import Task, TaskStatus, TaskPriority, User
from domain.events import TaskCompleted, UserRegistered
from domain.exceptions import TaskAlreadyCompleted
from domain.value_objects.email import Email, HashedPassword


# ── User ──────────────────────────────────────────────────────────────────────

def test_user_register_emits_event():
    user = User.register(
        user_id=uuid4(),
        email=Email("alice@example.com"),
        hashed_password=HashedPassword("hashed"),
        full_name="Alice",
    )
    events = user.collect_events()
    assert len(events) == 1
    assert isinstance(events[0], UserRegistered)
    assert events[0].email == "alice@example.com"


def test_collect_events_clears_list():
    user = User.register(uuid4(), Email("b@b.com"), HashedPassword("x"), "Bob")
    user.collect_events()
    assert user.collect_events() == []


# ── Task ──────────────────────────────────────────────────────────────────────

def _make_task(**kwargs) -> Task:
    defaults = dict(task_id=uuid4(), user_id=uuid4(), title="Buy milk")
    return Task(**{**defaults, **kwargs})


def test_task_complete_changes_status():
    task = _make_task()
    task.complete()
    assert task.status == TaskStatus.DONE


def test_task_complete_emits_event():
    task = _make_task()
    task.complete()
    events = task.collect_events()
    assert len(events) == 1
    assert isinstance(events[0], TaskCompleted)


def test_task_complete_twice_raises():
    task = _make_task()
    task.complete()
    with pytest.raises(TaskAlreadyCompleted):
        task.complete()


def test_task_update_changes_fields():
    task = _make_task(priority=TaskPriority.LOW)
    task.update(title="Buy bread", priority=TaskPriority.HIGH)
    assert task.title == "Buy bread"
    assert task.priority == TaskPriority.HIGH


def test_task_update_completed_raises():
    task = _make_task()
    task.complete()
    task.collect_events()
    with pytest.raises(TaskAlreadyCompleted):
        task.update(title="new title")


def test_task_belongs_to():
    uid = uuid4()
    task = _make_task(user_id=uid)
    assert task.belongs_to(uid) is True
    assert task.belongs_to(uuid4()) is False
