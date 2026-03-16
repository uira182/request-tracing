from typing import List

from app.domain.entities.product import Product
from app.domain.repositories.product_repository import ProductRepository
from app.infrastructure.cache.product_cache import ProductCache


class ProductNotFoundError(Exception):
    pass


class ProductService:
    def __init__(self, repository: ProductRepository, cache: ProductCache) -> None:
        self.repository = repository
        self.cache = cache

    def list_products(self, tenant_id: str, roles: list[str]) -> List[Product]:
        cached = self.cache.get_list(tenant_id=tenant_id, roles=roles)
        if cached is not None:
            return cached
        products = self.repository.list_for_tenant_and_roles(tenant_id=tenant_id, roles=roles)
        self.cache.set_list(tenant_id=tenant_id, roles=roles, products=products)
        return products

    def get_product_for_download(self, product_id: str, tenant_id: str, roles: list[str]) -> Product:
        product = self.repository.get_by_id_for_tenant_and_roles(
            product_id=product_id, tenant_id=tenant_id, roles=roles
        )
        if not product:
            raise ProductNotFoundError()
        return product

