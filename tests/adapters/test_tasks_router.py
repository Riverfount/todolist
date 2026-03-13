"""Integration tests — /api/v1/tasks/*"""
from datetime import datetime, UTC
from uuid import uuid4

import pytest

from application.schemas.schemas import TaskOutput
from domain.entities.models import TaskPriority, TaskStatus
from domain.exceptions import TaskAccessDenied, TaskNotFound

from .conftest import AUTHED_USER_ID


def _task_output(**kwargs) -> TaskOutput:
    defaults = dict(
        id=uuid4(),
        user_id=AUTHED_USER_ID,
        title="Buy milk",
        description="",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    return TaskOutput(**{**defaults, **kwargs})


AUTH_HEADERS = {"Authorization": "Bearer test-token"}


# ── POST /api/v1/tasks/ ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_task_returns_201(client, uc):
    uc.create_task.execute.return_value = _task_output(title="Buy milk")

    resp = await client.post(
        "/api/v1/tasks/",
        json={"title": "Buy milk"},
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["title"] == "Buy milk"
    assert body["status"] == "pending"
    uc.create_task.execute.assert_called_once()


@pytest.mark.asyncio
async def test_create_task_passes_priority(client, uc):
    uc.create_task.execute.return_value = _task_output(priority=TaskPriority.HIGH)

    resp = await client.post(
        "/api/v1/tasks/",
        json={"title": "Urgent", "priority": "high"},
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 201
    assert resp.json()["priority"] == "high"


@pytest.mark.asyncio
async def test_create_task_returns_422_when_title_missing(client, uc):
    resp = await client.post(
        "/api/v1/tasks/",
        json={"description": "no title"},
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 422
    uc.create_task.execute.assert_not_called()


# ── GET /api/v1/tasks/ ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_tasks_returns_200(client, uc):
    uc.list_tasks.execute.return_value = [_task_output(), _task_output()]

    resp = await client.get("/api/v1/tasks/", headers=AUTH_HEADERS)

    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_list_tasks_passes_status_filter(client, uc):
    uc.list_tasks.execute.return_value = []

    resp = await client.get(
        "/api/v1/tasks/",
        params={"status": "done"},
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 200
    call_args = uc.list_tasks.execute.call_args
    filters = call_args.args[1]
    assert filters.status == TaskStatus.DONE


# ── GET /api/v1/tasks/{task_id} ───────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_task_returns_200(client, uc):
    task = _task_output()
    uc.get_task.execute.return_value = task

    resp = await client.get(f"/api/v1/tasks/{task.id}", headers=AUTH_HEADERS)

    assert resp.status_code == 200
    assert resp.json()["id"] == str(task.id)


@pytest.mark.asyncio
async def test_get_task_returns_404_when_not_found(client, uc):
    task_id = uuid4()
    uc.get_task.execute.side_effect = TaskNotFound(task_id)

    resp = await client.get(f"/api/v1/tasks/{task_id}", headers=AUTH_HEADERS)

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_task_returns_403_when_access_denied(client, uc):
    task_id = uuid4()
    uc.get_task.execute.side_effect = TaskAccessDenied(task_id)

    resp = await client.get(f"/api/v1/tasks/{task_id}", headers=AUTH_HEADERS)

    assert resp.status_code == 403


# ── PATCH /api/v1/tasks/{task_id} ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_update_task_returns_200(client, uc):
    task = _task_output(title="Updated title")
    uc.update_task.execute.return_value = task

    resp = await client.patch(
        f"/api/v1/tasks/{task.id}",
        json={"title": "Updated title"},
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated title"


@pytest.mark.asyncio
async def test_update_task_returns_404_when_not_found(client, uc):
    task_id = uuid4()
    uc.update_task.execute.side_effect = TaskNotFound(task_id)

    resp = await client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"title": "x"},
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_task_returns_403_when_access_denied(client, uc):
    task_id = uuid4()
    uc.update_task.execute.side_effect = TaskAccessDenied(task_id)

    resp = await client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"title": "x"},
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 403


# ── POST /api/v1/tasks/{task_id}/complete ────────────────────────────────────

@pytest.mark.asyncio
async def test_complete_task_returns_200(client, uc):
    task = _task_output(status=TaskStatus.DONE)
    uc.complete_task.execute.return_value = task

    resp = await client.post(
        f"/api/v1/tasks/{task.id}/complete",
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


@pytest.mark.asyncio
async def test_complete_task_returns_404_when_not_found(client, uc):
    task_id = uuid4()
    uc.complete_task.execute.side_effect = TaskNotFound(task_id)

    resp = await client.post(
        f"/api/v1/tasks/{task_id}/complete",
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_complete_task_returns_403_when_access_denied(client, uc):
    task_id = uuid4()
    uc.complete_task.execute.side_effect = TaskAccessDenied(task_id)

    resp = await client.post(
        f"/api/v1/tasks/{task_id}/complete",
        headers=AUTH_HEADERS,
    )

    assert resp.status_code == 403


# ── DELETE /api/v1/tasks/{task_id} ───────────────────────────────────────────

@pytest.mark.asyncio
async def test_delete_task_returns_204(client, uc):
    task_id = uuid4()
    uc.delete_task.execute.return_value = None

    resp = await client.delete(f"/api/v1/tasks/{task_id}", headers=AUTH_HEADERS)

    assert resp.status_code == 204
    uc.delete_task.execute.assert_called_once()


@pytest.mark.asyncio
async def test_delete_task_returns_404_when_not_found(client, uc):
    task_id = uuid4()
    uc.delete_task.execute.side_effect = TaskNotFound(task_id)

    resp = await client.delete(f"/api/v1/tasks/{task_id}", headers=AUTH_HEADERS)

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_task_returns_403_when_access_denied(client, uc):
    task_id = uuid4()
    uc.delete_task.execute.side_effect = TaskAccessDenied(task_id)

    resp = await client.delete(f"/api/v1/tasks/{task_id}", headers=AUTH_HEADERS)

    assert resp.status_code == 403
