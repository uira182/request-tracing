import json
import os
from unittest.mock import MagicMock, patch

import pytest

from app.domain.entities.product import Product
from app.infrastructure.cache.product_cache import ProductCache


def _make_product(product_id="prod-1"):
    return Product(
        id=product_id,
        tenant_id="tenant-a",
        name=f"Produto {product_id}",
        description="Desc",
        file_url="http://files.local/prod.txt",
        allowed_roles=["admin"],
    )


@pytest.fixture
def mock_redis():
    return MagicMock()


@pytest.fixture
def cache(mock_redis):
    os.environ["CACHE_TTL_SECONDS"] = "30"
    with patch(
        "app.infrastructure.cache.product_cache.get_redis_client",
        return_value=mock_redis,
    ):
        return ProductCache()


@pytest.mark.unit
class TestCacheKey:
    def test_key_includes_tenant_and_roles(self, cache):
        key = cache._key("tenant-a", ["admin"])
        assert "tenant-a" in key
        assert "admin" in key

    def test_key_sorts_roles_alphabetically(self, cache):
        key_a = cache._key("tenant-a", ["viewer", "admin"])
        key_b = cache._key("tenant-a", ["admin", "viewer"])
        assert key_a == key_b

    def test_keys_differ_for_different_tenants(self, cache):
        assert cache._key("tenant-a", ["admin"]) != cache._key("tenant-b", ["admin"])

    def test_keys_differ_for_different_roles(self, cache):
        assert cache._key("tenant-a", ["admin"]) != cache._key("tenant-a", ["viewer"])

    def test_duplicate_roles_deduplicated_in_key(self, cache):
        key_a = cache._key("tenant-a", ["admin", "admin"])
        key_b = cache._key("tenant-a", ["admin"])
        assert key_a == key_b


@pytest.mark.unit
class TestGetList:
    def test_returns_none_on_cache_miss(self, cache, mock_redis):
        mock_redis.get.return_value = None
        result = cache.get_list("tenant-a", ["admin"])
        assert result is None

    def test_returns_product_list_on_hit(self, cache, mock_redis):
        product = _make_product()
        payload = json.dumps([
            {
                "_id": product.id,
                "tenant_id": product.tenant_id,
                "name": product.name,
                "description": product.description,
                "file_url": product.file_url,
                "allowed_roles": product.allowed_roles,
            }
        ])
        mock_redis.get.return_value = payload.encode()

        result = cache.get_list("tenant-a", ["admin"])

        assert result is not None
        assert len(result) == 1
        assert result[0].id == "prod-1"
        assert result[0].name == "Produto prod-1"

    def test_returns_empty_list_when_cached_empty(self, cache, mock_redis):
        mock_redis.get.return_value = b"[]"
        result = cache.get_list("tenant-a", ["admin"])
        assert result == []


@pytest.mark.unit
class TestSetList:
    def test_calls_setex_with_correct_ttl(self, cache, mock_redis):
        products = [_make_product()]
        cache.set_list("tenant-a", ["admin"], products)
        mock_redis.setex.assert_called_once()
        _, ttl, _ = mock_redis.setex.call_args[0]
        assert ttl == 30

    def test_serializes_product_fields(self, cache, mock_redis):
        products = [_make_product("p-001")]
        cache.set_list("tenant-a", ["admin"], products)
        _, _, raw = mock_redis.setex.call_args[0]
        data = json.loads(raw)
        assert data[0]["_id"] == "p-001"
        assert data[0]["tenant_id"] == "tenant-a"
        assert data[0]["name"] == "Produto p-001"

    def test_stores_multiple_products(self, cache, mock_redis):
        products = [_make_product(f"p-{i}") for i in range(3)]
        cache.set_list("tenant-a", ["admin"], products)
        _, _, raw = mock_redis.setex.call_args[0]
        data = json.loads(raw)
        assert len(data) == 3
