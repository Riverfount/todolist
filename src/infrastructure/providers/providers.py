from collections.abc import AsyncIterator

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine, async_sessionmaker

from adapters.external.publisher import LogEventPublisher
from adapters.external.security import JWTSecurity
from adapters.repositories.repositories import UserRepository, TaskRepository, RefreshTokenRepository
from application.interfaces.ports import EventPort, SecurityPort
from application.use_cases.use_cases import (
    RegisterUser, Login, RefreshTokens, Logout,
    CreateTask, ListTasks, GetTask, UpdateTask, CompleteTask, DeleteTask,
)
from domain.repositories.ports import UserPort, TaskPort, RefreshTokenPort
from infrastructure.config.settings import settings, get_database_url


class DatabaseProvider(Provider):
    @provide(scope=Scope.APP)
    def engine(self) -> AsyncEngine:
        return create_async_engine(
            get_database_url(),
            pool_pre_ping=True,
            echo=settings.DEBUG,
        )

    @provide(scope=Scope.APP)
    def session_factory(self, engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
        return async_sessionmaker(engine, expire_on_commit=False)

    @provide(scope=Scope.REQUEST)
    async def session(
        self, factory: async_sessionmaker[AsyncSession]
    ) -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            async with session.begin():
                yield session   # commit on success, rollback on exception


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def security(self) -> SecurityPort:
        return JWTSecurity(
            secret=settings.JWT_SECRET,
            algorithm=settings.JWT_ALGORITHM,
            access_expire_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            refresh_expire_days=settings.REFRESH_TOKEN_EXPIRE_DAYS,
        )

    @provide(scope=Scope.APP)
    def publisher(self) -> EventPort:
        return LogEventPublisher()


class RepositoryProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def user_port(self, session: AsyncSession) -> UserPort:
        return UserRepository(session)

    @provide(scope=Scope.REQUEST)
    def task_port(self, session: AsyncSession) -> TaskPort:
        return TaskRepository(session)

    @provide(scope=Scope.REQUEST)
    def refresh_token_port(self, session: AsyncSession) -> RefreshTokenPort:
        return RefreshTokenRepository(session)


class UseCaseProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def register_user(self, repo: UserPort, security: SecurityPort, publisher: EventPort) -> RegisterUser:
        return RegisterUser(repo, security, publisher)

    @provide(scope=Scope.REQUEST)
    def login(self, user_repo: UserPort, token_repo: RefreshTokenPort, security: SecurityPort) -> Login:
        return Login(user_repo, token_repo, security)

    @provide(scope=Scope.REQUEST)
    def refresh_tokens(self, token_repo: RefreshTokenPort, security: SecurityPort) -> RefreshTokens:
        return RefreshTokens(token_repo, security)

    @provide(scope=Scope.REQUEST)
    def logout(self, token_repo: RefreshTokenPort) -> Logout:
        return Logout(token_repo)

    @provide(scope=Scope.REQUEST)
    def create_task(self, repo: TaskPort, publisher: EventPort) -> CreateTask:
        return CreateTask(repo, publisher)

    @provide(scope=Scope.REQUEST)
    def list_tasks(self, repo: TaskPort) -> ListTasks:
        return ListTasks(repo)

    @provide(scope=Scope.REQUEST)
    def get_task(self, repo: TaskPort) -> GetTask:
        return GetTask(repo)

    @provide(scope=Scope.REQUEST)
    def update_task(self, repo: TaskPort) -> UpdateTask:
        return UpdateTask(repo)

    @provide(scope=Scope.REQUEST)
    def complete_task(self, repo: TaskPort, publisher: EventPort) -> CompleteTask:
        return CompleteTask(repo, publisher)

    @provide(scope=Scope.REQUEST)
    def delete_task(self, repo: TaskPort, publisher: EventPort) -> DeleteTask:
        return DeleteTask(repo, publisher)
