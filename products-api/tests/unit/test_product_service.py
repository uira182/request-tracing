from unittest.mock import MagicMock

import pytest

from app.domain.entities.product import Product
from app.domain.services.product_service import ProductNotFoundError, ProductService


def _make_product(product_id="prod-1", name="Produto A1"):
    return Product(
        id=product_id,
        tenant_id="tenant-a",
        name=name,
        description=f"Desc {name}",
        file_url=f"http://files.local/{name}.txt",
        allowed_roles=["admin"],
    )


@pytest.fixture
def mock_repo():
    return MagicMock()


@pytest.fixture
def mock_cache():
    return MagicMock()


@pytest.fixture
def service(mock_repo, mock_cache):
    return ProductService(repository=mock_repo, cache=mock_cache)


@pytest.mark.unit
class TestListProducts:
    def test_returns_cached_result_on_hit(self, service, mock_repo, mock_cache):
        cached = [_make_product()]
        mock_cache.get_list.return_value = cached

        result = service.list_products("tenant-a", ["admin"])

        assert result == cached
        mock_repo.list_for_tenant_and_roles.assert_not_called()

    def test_queries_repo_on_cache_miss(self, service, mock_repo, mock_cache):
        mock_cache.get_list.return_value = None
        db_products = [_make_product("p1"), _make_product("p2")]
        mock_repo.list_for_tenant_and_roles.return_value = db_products

        result = service.list_products("tenant-a", ["admin"])

        assert result == db_products
        mock_repo.list_for_tenant_and_roles.assert_called_once_with(
            tenant_id="tenant-a", roles=["admin"]
        )

    def test_stores_result_in_cache_after_miss(self, service, mock_repo, mock_cache):
        mock_cache.get_list.return_value = None
        products = [_make_product()]
        mock_repo.list_for_tenant_and_roles.return_value = products

        service.list_products("tenant-a", ["admin"])

        mock_cache.set_list.assert_called_once_with(
            tenant_id="tenant-a", roles=["admin"], products=products
        )

    def test_does_not_update_cache_on_hit(self, service, mock_cache):
        mock_cache.get_list.return_value = [_make_product()]

        service.list_products("tenant-a", ["admin"])

        mock_cache.set_list.assert_not_called()

    def test_returns_empty_list_from_repo(self, service, mock_repo, mock_cache):
        mock_cache.get_list.return_value = None
        mock_repo.list_for_tenant_and_roles.return_value = []

        result = service.list_products("tenant-a", ["admin"])

        assert result == []


@pytest.mark.unit
class TestGetProductForDownload:
    def test_returns_product_when_found(self, service, mock_repo):
        product = _make_product("p1")
        mock_repo.get_by_id_for_tenant_and_roles.return_value = product

        result = service.get_product_for_download("p1", "tenant-a", ["admin"])

        assert result is product

    def test_raises_product_not_found_when_none(self, service, mock_repo):
        mock_repo.get_by_id_for_tenant_and_roles.return_value = None

        with pytest.raises(ProductNotFoundError):
            service.get_product_for_download("unknown-id", "tenant-a", ["admin"])

    def test_calls_repo_with_correct_args(self, service, mock_repo):
        mock_repo.get_by_id_for_tenant_and_roles.return_value = _make_product()

        service.get_product_for_download("p1", "tenant-a", ["admin", "viewer"])

        mock_repo.get_by_id_for_tenant_and_roles.assert_called_once_with(
            product_id="p1", tenant_id="tenant-a", roles=["admin", "viewer"]
        )
