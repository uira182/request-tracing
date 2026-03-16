import os
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("AUTH_SECRET_KEY", "test-secret-key-unit")
os.environ.setdefault("AUTH_TOKEN_EXPIRES_MINUTES", "60")
os.environ.setdefault("MONGO_URI", "mongodb://localhost:27017")
os.environ.setdefault("MONGO_DB", "test_db")
os.environ.setdefault("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
os.environ.setdefault("OTEL_TRACES_EXPORTER", "none")


@pytest.fixture(scope="session", autouse=True)
def disable_otel():
    with patch("app.infrastructure.observability.otel.configure_opentelemetry"):
        yield


@pytest.fixture
def sample_user_dict():
    return {
        "_id": "507f1f77bcf86cd799439011",
        "tenant_id": "tenant-a",
        "email": "user@tenant-a.com",
        "password_hash": "$2b$12$abc",
        "roles": ["admin"],
    }
