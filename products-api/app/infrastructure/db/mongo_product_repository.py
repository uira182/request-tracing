from typing import List, Optional

from bson import ObjectId

from app.domain.entities.product import Product
from app.domain.repositories.product_repository import ProductRepository
from app.infrastructure.db.mongo_client import get_database


class MongoProductRepository(ProductRepository):
    def __init__(self) -> None:
        self.db = get_database()
        self.collection = self.db["products"]

    def list_for_tenant_and_roles(self, tenant_id: str, roles: list[str]) -> List[Product]:
        query = {"tenant_id": tenant_id, "allowed_roles": {"$in": roles}}
        docs = list(self.collection.find(query).sort("name", 1))
        return [Product.from_dict(d) for d in docs]

    def get_by_id_for_tenant_and_roles(
        self, product_id: str, tenant_id: str, roles: list[str]
    ) -> Optional[Product]:
        try:
            oid = ObjectId(product_id)
        except Exception:
            return None
        query = {"_id": oid, "tenant_id": tenant_id, "allowed_roles": {"$in": roles}}
        doc = self.collection.find_one(query)
        if not doc:
            return None
        return Product.from_dict(doc)

