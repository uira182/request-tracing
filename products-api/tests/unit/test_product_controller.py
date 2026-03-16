from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.domain.entities.product import Product
from app.domain.services.product_service import ProductNotFoundError
from app.infrastructure.security.auth_context import AuthContext
from app.infrastructure.security.token_validator import get_auth_context
from app.infrastructure.tracing.tracing_middleware import TracingMiddleware
from app.interfaces.controllers.product_controller import router


def _make_product(product_id="prod-1", name="Produto A1"):
    return Product(
        id=product_id,
        tenant_id="tenant-a",
        name=name,
        description=f"Descricao de {name}",
        file_url=f"http://files.local/{name}.txt",
        allowed_roles=["admin"],
    )


def _make_auth_context():
    return AuthContext(user_id="user-1", tenant_id="tenant-a", roles=["admin"])


@pytest.fixture
def mock_service():
    svc = MagicMock()
    svc.list_products.return_value = [_make_product("p1", "Produto A1"), _make_product("p2", "Produto A2")]
    svc.get_product_for_download.return_value = _make_product("p1", "Produto A1")
    return svc


@pytest.fixture
def client(mock_service):
    app = FastAPI()
    app.add_middleware(TracingMiddleware, service_name="products-api-test")
    app.include_router(router)
    app.dependency_overrides[get_auth_context] = lambda: _make_auth_context()
    with patch(
        "app.interfaces.controllers.product_controller.get_product_service",
        return_value=mock_service,
    ):
        with TestClient(app, raise_server_exceptions=True) as c:
            yield c, mock_service


@pytest.fixture
def client_no_auth(mock_service):
    app = FastAPI()
    app.include_router(router)
    with patch(
        "app.interfaces.controllers.product_controller.get_product_service",
        return_value=mock_service,
    ):
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


@pytest.mark.unit
class TestListProductsEndpoint:
    def test_returns_200_with_valid_auth(self, client):
        c, _ = client
        response = c.get("/products")
        assert response.status_code == 200

    def test_returns_items_list(self, client):
        c, _ = client
        body = c.get("/products").json()
        assert "items" in body
        assert len(body["items"]) == 2

    def test_items_contain_id_name_description(self, client):
        c, _ = client
        items = c.get("/products").json()["items"]
        assert all("id" in item for item in items)
        assert all("name" in item for item in items)
        assert all("description" in item for item in items)

    def test_calls_service_with_tenant_and_roles(self, client):
        c, svc = client
        c.get("/products")
        svc.list_products.assert_called_once_with(tenant_id="tenant-a", roles=["admin"])

    def test_returns_empty_items_when_no_products(self, client):
        c, svc = client
        svc.list_products.return_value = []
        body = c.get("/products").json()
        assert body["items"] == []

    def test_returns_401_without_auth_header(self, client_no_auth):
        response = client_no_auth.get("/products")
        assert response.status_code == 401

    def test_echoes_x_trace_id(self, client):
        c, _ = client
        trace_id = "trace-abc-123"
        response = c.get("/products", headers={"X-Trace-Id": trace_id})
        assert response.headers.get("x-trace-id") == trace_id


@pytest.mark.unit
class TestDownloadProductEndpoint:
    def test_returns_200_with_valid_product(self, client):
        c, _ = client
        response = c.get("/products/p1/download")
        assert response.status_code == 200

    def test_response_has_content_disposition_attachment(self, client):
        c, _ = client
        response = c.get("/products/p1/download")
        assert "attachment" in response.headers.get("content-disposition", "")

    def test_response_is_plain_text(self, client):
        c, _ = client
        response = c.get("/products/p1/download")
        assert "text/plain" in response.headers.get("content-type", "")

    def test_response_body_contains_product_info(self, client):
        c, _ = client
        response = c.get("/products/p1/download")
        assert "tenant_id=tenant-a" in response.text
        assert "product_id=p1" in response.text

    def test_returns_404_when_product_not_found(self, client):
        c, svc = client
        svc.get_product_for_download.side_effect = ProductNotFoundError()
        response = c.get("/products/unknown/download")
        assert response.status_code == 404

    def test_calls_service_with_correct_args(self, client):
        c, svc = client
        c.get("/products/p1/download")
        svc.get_product_for_download.assert_called_once_with(
            product_id="p1", tenant_id="tenant-a", roles=["admin"]
        )

    def test_returns_401_without_auth_header(self, client_no_auth):
        response = client_no_auth.get("/products/p1/download")
        assert response.status_code == 401
