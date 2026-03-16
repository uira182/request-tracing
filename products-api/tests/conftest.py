import os
from datetime import datetime, timedelta, timezone
from typing import List
from unittest.mock import MagicMock, patch

import pytest
from jose import jwt

os.environ.setdefault("AUTH_SECRET_KEY", "test-secret-key-unit")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("CACHE_TTL_SECONDS", "30")
os.environ.setdefault("MONGO_URI", "mongodb://localhost:27017")
os.environ.setdefault("MONGO_DB", "test_db")
os.environ.setdefault("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
os.environ.setdefault("OTEL_TRACES_EXPORTER", "none")


@pytest.fixture(scope="session", autouse=True)
def disable_otel():
    with patch("app.infrastructure.observability.otel.configure_opentelemetry"):
        yield


def _make_product_dict(product_id="prod-1", name="Produto A1", roles=None):
    return {
        "_id": product_id,
        "tenant_id": "tenant-a",
        "name": name,
        "description": f"Descricao de {name}",
        "file_url": f"http://files.local/tenant-a/{name}.txt",
        "allowed_roles": roles or ["admin"],
    }


@pytest.fixture
def sample_product_dict():
    return _make_product_dict()


@pytest.fixture
def sample_product_list():
    from app.domain.entities.product import Product
    return [
        Product.from_dict(_make_product_dict(f"prod-{i}", f"Produto A{i}"))
        for i in range(1, 6)
    ]


@pytest.fixture
def valid_token():
    payload = {
        "sub": "user-id-1",
        "tenant_id": "tenant-a",
        "roles": ["admin"],
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
    }
    return jwt.encode(payload, "test-secret-key-unit", algorithm="HS256")
