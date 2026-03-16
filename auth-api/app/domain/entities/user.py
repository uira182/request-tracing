from typing import List, Optional


class User:
    def __init__(
        self,
        id: str,
        tenant_id: str,
        email: str,
        password_hash: str,
        roles: List[str],
    ) -> None:
        self.id = id
        self.tenant_id = tenant_id
        self.email = email
        self.password_hash = password_hash
        self.roles = roles

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(
            id=str(data["_id"]),
            tenant_id=data["tenant_id"],
            email=data["email"],
            password_hash=data["password_hash"],
            roles=list(data.get("roles", [])),
        )

