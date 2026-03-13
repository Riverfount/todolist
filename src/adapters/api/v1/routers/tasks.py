from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Depends, Query

from adapters.api.v1.dependencies import get_current_user_id
from adapters.api.v1.schemas.http_schemas import (
    CreateTaskRequest, UpdateTaskRequest, TaskResponse,
)
from application.schemas.schemas import (
    CreateTaskInput, UpdateTaskInput, TaskFilterInput,
)
from application.use_cases.use_cases import (
    CreateTask, ListTasks, GetTask, UpdateTask, CompleteTask, DeleteTask,
)
from domain.entities.models import TaskPriority, TaskStatus

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
    dependencies=[Depends(get_current_user_id)],  # all routes require auth
)


@router.post("/", response_model=TaskResponse, status_code=201, summary="Create a task")
@inject
async def create_task(
    body: CreateTaskRequest,
    use_case: FromDishka[CreateTask],
    user_id: UUID = Depends(get_current_user_id),
) -> TaskResponse:
    result = await use_case.execute(
        user_id,
        CreateTaskInput(
            title=body.title,
            description=body.description,
            priority=body.priority,
        ),
    )
    return TaskResponse.model_validate(result.model_dump())


@router.get("/", response_model=list[TaskResponse], summary="List tasks (with optional filters)")
@inject
async def list_tasks(
    use_case: FromDishka[ListTasks],
    user_id: UUID = Depends(get_current_user_id),
    status: TaskStatus | None = Query(default=None),
    priority: TaskPriority | None = Query(default=None),
) -> list[TaskResponse]:
    results = await use_case.execute(
        user_id,
        TaskFilterInput(status=status, priority=priority),
    )
    return [TaskResponse.model_validate(r.model_dump()) for r in results]


@router.get("/{task_id}", response_model=TaskResponse, summary="Get a single task")
@inject
async def get_task(
    task_id: UUID,
    use_case: FromDishka[GetTask],
    user_id: UUID = Depends(get_current_user_id),
) -> TaskResponse:
    result = await use_case.execute(user_id, task_id)
    return TaskResponse.model_validate(result.model_dump())


@router.patch("/{task_id}", response_model=TaskResponse, summary="Update task fields")
@inject
async def update_task(
    task_id: UUID,
    body: UpdateTaskRequest,
    use_case: FromDishka[UpdateTask],
    user_id: UUID = Depends(get_current_user_id),
) -> TaskResponse:
    result = await use_case.execute(
        user_id,
        task_id,
        UpdateTaskInput(
            title=body.title,
            description=body.description,
            priority=body.priority,
        ),
    )
    return TaskResponse.model_validate(result.model_dump())


@router.post("/{task_id}/complete", response_model=TaskResponse, summary="Mark task as done")
@inject
async def complete_task(
    task_id: UUID,
    use_case: FromDishka[CompleteTask],
    user_id: UUID = Depends(get_current_user_id),
) -> TaskResponse:
    result = await use_case.execute(user_id, task_id)
    return TaskResponse.model_validate(result.model_dump())


@router.delete("/{task_id}", status_code=204, summary="Delete a task")
@inject
async def delete_task(
    task_id: UUID,
    use_case: FromDishka[DeleteTask],
    user_id: UUID = Depends(get_current_user_id),
) -> None:
    await use_case.execute(user_id, task_id)
