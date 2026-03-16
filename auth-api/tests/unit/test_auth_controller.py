from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.domain.entities.user import User
from app.domain.services.auth_service import InvalidCredentialsError
from app.infrastructure.tracing.tracing_middleware import TracingMiddleware
from app.interfaces.controllers.auth_controller import router


def _make_user():
    return User(
        id="user-id-1",
        tenant_id="tenant-a",
        email="user@tenant-a.com",
        password_hash="$2b$12$hash",
        roles=["admin"],
    )


@pytest.fixture
def mock_service():
    svc = MagicMock()
    svc.authenticate.return_value = ("jwt.token.here", _make_user())
    return svc


@pytest.fixture
def client(mock_service):
    app = FastAPI()
    app.add_middleware(TracingMiddleware, service_name="auth-api-test")
    app.include_router(router)
    with patch(
        "app.interfaces.controllers.auth_controller.get_auth_service",
        return_value=mock_service,
    ):
        with TestClient(app, raise_server_exceptions=True) as c:
            yield c, mock_service


@pytest.mark.unit
class TestLoginEndpoint:
    def test_returns_200_on_valid_credentials(self, client):
        c, _ = client
        response = c.post(
            "/login",
            json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        )
        assert response.status_code == 200

    def test_response_contains_access_token(self, client):
        c, _ = client
        response = c.post(
            "/login",
            json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        )
        body = response.json()
        assert "access_token" in body
        assert body["access_token"] == "jwt.token.here"

    def test_response_contains_tenant_id_and_roles(self, client):
        c, _ = client
        response = c.post(
            "/login",
            json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        )
        body = response.json()
        assert body["tenant_id"] == "tenant-a"
        assert body["roles"] == ["admin"]
        assert body["token_type"] == "bearer"

    def test_returns_401_on_invalid_credentials(self, client):
        c, svc = client
        svc.authenticate.side_effect = InvalidCredentialsError()
        response = c.post(
            "/login",
            json={"email": "user@tenant-a.com", "password": "wrong"},
        )
        assert response.status_code == 401

    def test_returns_422_for_invalid_email_format(self, client):
        c, _ = client
        response = c.post(
            "/login",
            json={"email": "not-an-email", "password": "AdminTenantA123"},
        )
        assert response.status_code == 422

    def test_returns_422_when_password_missing(self, client):
        c, _ = client
        response = c.post(
            "/login",
            json={"email": "user@tenant-a.com"},
        )
        assert response.status_code == 422

    def test_returns_422_when_email_missing(self, client):
        c, _ = client
        response = c.post(
            "/login",
            json={"password": "AdminTenantA123"},
        )
        assert response.status_code == 422

    def test_returns_422_for_empty_body(self, client):
        c, _ = client
        response = c.post("/login", json={})
        assert response.status_code == 422

    def test_echoes_x_trace_id_header(self, client):
        c, _ = client
        trace_id = "test-trace-id-12345"
        response = c.post(
            "/login",
            json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
            headers={"X-Trace-Id": trace_id},
        )
        assert response.headers.get("x-trace-id") == trace_id

    def test_generates_x_trace_id_when_absent(self, client):
        c, _ = client
        response = c.post(
            "/login",
            json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        )
        assert "x-trace-id" in response.headers
        assert len(response.headers["x-trace-id"]) > 0

    def test_response_contains_x_otel_trace_id_when_span_is_recording(self, client):
        from unittest.mock import MagicMock
        from opentelemetry.trace import SpanContext, TraceFlags
        mock_span = MagicMock()
        mock_span.is_recording.return_value = True
        mock_span.get_span_context.return_value = SpanContext(
            trace_id=0x4BF92F3577B34DA6A3CE929D0E0E4736,
            span_id=0x00F067AA0BA902B7,
            is_remote=False,
            trace_flags=TraceFlags(0x01),
        )
        c, _ = client
        with patch("app.infrastructure.tracing.tracing_middleware.trace.get_current_span", return_value=mock_span):
            response = c.post(
                "/login",
                json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
            )
        assert "x-otel-trace-id" in response.headers
        assert response.headers["x-otel-trace-id"] == "4bf92f3577b34da6a3ce929d0e0e4736"
