from fastapi import APIRouter, HTTPException, Request, status

from app.domain.services.auth_service import AuthService, InvalidCredentialsError
from app.infrastructure.db.mongo_user_repository import MongoUserRepository
from app.infrastructure.security.password_service import PasswordService
from app.infrastructure.security.token_service import TokenService
from app.interfaces.dto.auth_dto import LoginRequest, LoginResponse


router = APIRouter()


def get_auth_service() -> AuthService:
    repository = MongoUserRepository()
    password_service = PasswordService()
    token_service = TokenService()
    return AuthService(repository, password_service, token_service)


@router.post("/login", response_model=LoginResponse)
def login(request: Request, payload: LoginRequest) -> LoginResponse:
    service = get_auth_service()
    try:
        token, user = service.authenticate(payload.email, payload.password)
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        tenant_id=user.tenant_id,
        roles=user.roles,
    )

