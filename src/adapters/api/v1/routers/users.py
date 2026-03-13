from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter

from adapters.api.v1.schemas.http_schemas import RegisterUserRequest, UserResponse
from application.schemas.schemas import RegisterUserInput
from application.use_cases.use_cases import RegisterUser

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/", response_model=UserResponse, status_code=201, summary="Register a new user")
@inject
async def register_user(
    body: RegisterUserRequest,
    use_case: FromDishka[RegisterUser],
) -> UserResponse:
    result = await use_case.execute(
        RegisterUserInput(
            email=body.email,
            password=body.password,
            full_name=body.full_name,
        )
    )
    return UserResponse.model_validate(result.model_dump())
