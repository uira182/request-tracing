from dataclasses import dataclass


@dataclass(frozen=True)
class AuthContext:
    user_id: str
    tenant_id: str
    roles: list[str]

