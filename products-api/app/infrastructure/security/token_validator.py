import os
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.infrastructure.security.auth_context import AuthContext


_bearer = HTTPBearer(auto_error=False)


class TokenValidator:
    def __init__(self) -> None:
        self.secret_key = os.getenv("AUTH_SECRET_KEY", "change-me")
        self.algorithm = "HS256"

    def validate(self, token: str) -> AuthContext:
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        user_id = payload.get("sub")
        tenant_id = payload.get("tenant_id")
        roles = payload.get("roles", [])
        if not user_id or not tenant_id or not isinstance(roles, list):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        return AuthContext(user_id=str(user_id), tenant_id=str(tenant_id), roles=[str(r) for r in roles])


def get_auth_context(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> AuthContext:
    if not creds or not creds.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    validator = TokenValidator()
    return validator.validate(creds.credentials)

