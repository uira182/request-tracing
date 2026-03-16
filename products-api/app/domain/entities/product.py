from typing import List


class Product:
    def __init__(
        self,
        id: str,
        tenant_id: str,
        name: str,
        description: str,
        file_url: str,
        allowed_roles: List[str],
    ) -> None:
        self.id = id
        self.tenant_id = tenant_id
        self.name = name
        self.description = description
        self.file_url = file_url
        self.allowed_roles = allowed_roles

    @classmethod
    def from_dict(cls, data: dict) -> "Product":
        return cls(
            id=str(data["_id"]),
            tenant_id=data["tenant_id"],
            name=data["name"],
            description=data.get("description", ""),
            file_url=data.get("file_url", ""),
            allowed_roles=list(data.get("allowed_roles", [])),
        )

