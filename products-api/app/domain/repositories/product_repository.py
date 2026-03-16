from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.entities.product import Product


class ProductRepository(ABC):
    @abstractmethod
    def list_for_tenant_and_roles(self, tenant_id: str, roles: list[str]) -> List[Product]:
        raise NotImplementedError()

    @abstractmethod
    def get_by_id_for_tenant_and_roles(
        self, product_id: str, tenant_id: str, roles: list[str]
    ) -> Optional[Product]:
        raise NotImplementedError()

