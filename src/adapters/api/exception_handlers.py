from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from domain.exceptions import (
    DomainException,
    UserNotFound, EmailAlreadyTaken, InvalidCredentials,
    TaskNotFound, TaskAccessDenied, TaskAlreadyCompleted,
    InvalidToken, RefreshTokenNotFound,
)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(EmailAlreadyTaken)
    async def email_taken(_: Request, exc: EmailAlreadyTaken) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(InvalidCredentials)
    async def invalid_credentials(_: Request, exc: InvalidCredentials) -> JSONResponse:
        return JSONResponse(status_code=401, content={"detail": str(exc)})

    @app.exception_handler(UserNotFound)
    async def user_not_found(_: Request, exc: UserNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(TaskNotFound)
    async def task_not_found(_: Request, exc: TaskNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(TaskAccessDenied)
    async def task_access_denied(_: Request, exc: TaskAccessDenied) -> JSONResponse:
        return JSONResponse(status_code=403, content={"detail": str(exc)})

    @app.exception_handler(TaskAlreadyCompleted)
    async def task_already_completed(_: Request, exc: TaskAlreadyCompleted) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(InvalidToken)
    async def invalid_token(_: Request, exc: InvalidToken) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"detail": str(exc)},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(RefreshTokenNotFound)
    async def refresh_token_not_found(_: Request, exc: RefreshTokenNotFound) -> JSONResponse:
        return JSONResponse(status_code=401, content={"detail": str(exc)})

    @app.exception_handler(DomainException)
    async def generic_domain(_: Request, exc: DomainException) -> JSONResponse:
        """Catch-all for any unhandled domain exception."""
        return JSONResponse(status_code=400, content={"detail": str(exc)})
