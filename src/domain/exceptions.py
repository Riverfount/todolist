class DomainException(Exception):
    """Base para todas as exceções de negócio."""


# ── User ──────────────────────────────────────────────────────────────────────
class UserNotFound(DomainException):
    def __init__(self, user_id: object) -> None:
        super().__init__(f"User '{user_id}' not found.")


class EmailAlreadyTaken(DomainException):
    def __init__(self, email: str) -> None:
        super().__init__(f"Email '{email}' is already registered.")


class InvalidCredentials(DomainException):
    def __init__(self) -> None:
        super().__init__("Invalid email or password.")


# ── Task ──────────────────────────────────────────────────────────────────────
class TaskNotFound(DomainException):
    def __init__(self, task_id: object) -> None:
        super().__init__(f"Task '{task_id}' not found.")


class TaskAccessDenied(DomainException):
    def __init__(self, task_id: object) -> None:
        super().__init__(f"Access denied for task '{task_id}'.")


class TaskAlreadyCompleted(DomainException):
    def __init__(self, task_id: object) -> None:
        super().__init__(f"Task '{task_id}' is already completed.")


# ── Auth ──────────────────────────────────────────────────────────────────────
class InvalidToken(DomainException):
    def __init__(self) -> None:
        super().__init__("Token is invalid or expired.")


class RefreshTokenNotFound(DomainException):
    def __init__(self) -> None:
        super().__init__("Refresh token not found or already revoked.")
