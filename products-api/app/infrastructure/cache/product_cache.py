import json
import os
from typing import Optional

from app.domain.entities.product import Product
from app.infrastructure.cache.redis_client import get_redis_client


class ProductCache:
    def __init__(self) -> None:
        self.client = get_redis_client()
        self.ttl_seconds = int(os.getenv("CACHE_TTL_SECONDS", "30"))

    def _key(self, tenant_id: str, roles: list[str]) -> str:
        roles_key = ",".join(sorted(set(roles)))
        return f"products:list:{tenant_id}:{roles_key}"

    def get_list(self, tenant_id: str, roles: list[str]) -> Optional[list[Product]]:
        raw = self.client.get(self._key(tenant_id, roles))
        if not raw:
            return None
        data = json.loads(raw)
        return [Product.from_dict(d) for d in data]

    def set_list(self, tenant_id: str, roles: list[str], products: list[Product]) -> None:
        payload = [
            {
                "_id": p.id,
                "tenant_id": p.tenant_id,
                "name": p.name,
                "description": p.description,
                "file_url": p.file_url,
                "allowed_roles": p.allowed_roles,
            }
            for p in products
        ]
        self.client.setex(self._key(tenant_id, roles), self.ttl_seconds, json.dumps(payload))

