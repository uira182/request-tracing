import os
from datetime import datetime, timedelta, timezone
from typing import List

from jose import jwt


class TokenService:
    def __init__(self) -> None:
        self.secret_key = os.getenv("AUTH_SECRET_KEY", "change-me")
        self.algorithm = "HS256"
        minutes = int(os.getenv("AUTH_TOKEN_EXPIRES_MINUTES", "60"))
        self.expires_delta = timedelta(minutes=minutes)

    def create_access_token(self, subject: str, tenant_id: str, roles: List[str]) -> str:
        now = datetime.now(timezone.utc)
        expire = now + self.expires_delta
        payload = {
            "sub": subject,
            "tenant_id": tenant_id,
            "roles": roles,
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

