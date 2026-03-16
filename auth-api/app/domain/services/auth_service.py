from typing import Tuple

from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.infrastructure.security.password_service import PasswordService
from app.infrastructure.security.token_service import TokenService


class InvalidCredentialsError(Exception):
    pass


class AuthService:
    def __init__(
        self,
        user_repository: UserRepository,
        password_service: PasswordService,
        token_service: TokenService,
    ) -> None:
        self.user_repository = user_repository
        self.password_service = password_service
        self.token_service = token_service

    def authenticate(self, email: str, password: str) -> Tuple[str, User]:
        user = self.user_repository.find_by_email(email)
        if not user:
            raise InvalidCredentialsError()
        if not self.password_service.verify(password, user.password_hash):
            raise InvalidCredentialsError()
        token = self.token_service.create_access_token(
            subject=user.id,
            tenant_id=user.tenant_id,
            roles=user.roles,
        )
        return token, user

