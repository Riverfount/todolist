from domain.entities.models import User, Task, TaskPriority, TaskStatus
from domain.value_objects.email import Email, HashedPassword
from infrastructure.database.models.orm import UserModel, TaskModel


class UserMapper:
    @staticmethod
    def to_entity(row: UserModel) -> User:
        return User(
            user_id=row.id,
            email=Email(row.email),
            hashed_password=HashedPassword(row.hashed_password),
            full_name=row.full_name,
            created_at=row.created_at,
        )

    @staticmethod
    def to_model(user: User) -> UserModel:
        return UserModel(
            id=user.id,
            email=str(user.email),
            hashed_password=str(user.hashed_password),
            full_name=user.full_name,
            created_at=user.created_at,
        )


class TaskMapper:
    @staticmethod
    def to_entity(row: TaskModel) -> Task:
        return Task(
            task_id=row.id,
            user_id=row.user_id,
            title=row.title,
            description=row.description,
            priority=TaskPriority(row.priority),
            status=TaskStatus(row.status),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def to_model(task: Task) -> TaskModel:
        return TaskModel(
            id=task.id,
            user_id=task.user_id,
            title=task.title,
            description=task.description,
            priority=task.priority.value,
            status=task.status.value,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )
