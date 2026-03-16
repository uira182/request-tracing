import os
from datetime import datetime, timezone

import pytest
from jose import jwt

from app.infrastructure.security.token_service import TokenService


@pytest.fixture
def svc():
    os.environ["AUTH_SECRET_KEY"] = "test-secret-key-unit"
    os.environ["AUTH_TOKEN_EXPIRES_MINUTES"] = "60"
    return TokenService()


@pytest.mark.unit
class TestTokenServiceCreateAccessToken:
    def test_returns_non_empty_string(self, svc):
        token = svc.create_access_token("user-1", "tenant-a", ["admin"])
        assert isinstance(token, str)
        assert len(token) > 0

    def test_token_contains_sub_claim(self, svc):
        token = svc.create_access_token("user-1", "tenant-a", ["admin"])
        payload = jwt.decode(token, "test-secret-key-unit", algorithms=["HS256"])
        assert payload["sub"] == "user-1"

    def test_token_contains_tenant_id(self, svc):
        token = svc.create_access_token("user-1", "tenant-a", ["admin"])
        payload = jwt.decode(token, "test-secret-key-unit", algorithms=["HS256"])
        assert payload["tenant_id"] == "tenant-a"

    def test_token_contains_roles(self, svc):
        token = svc.create_access_token("user-1", "tenant-a", ["admin", "viewer"])
        payload = jwt.decode(token, "test-secret-key-unit", algorithms=["HS256"])
        assert payload["roles"] == ["admin", "viewer"]

    def test_token_contains_exp_claim(self, svc):
        token = svc.create_access_token("user-1", "tenant-a", ["admin"])
        payload = jwt.decode(token, "test-secret-key-unit", algorithms=["HS256"])
        assert "exp" in payload

    def test_token_contains_iat_claim(self, svc):
        token = svc.create_access_token("user-1", "tenant-a", ["admin"])
        payload = jwt.decode(token, "test-secret-key-unit", algorithms=["HS256"])
        assert "iat" in payload

    def test_exp_is_in_the_future(self, svc):
        token = svc.create_access_token("user-1", "tenant-a", ["admin"])
        payload = jwt.decode(token, "test-secret-key-unit", algorithms=["HS256"])
        now = int(datetime.now(timezone.utc).timestamp())
        assert payload["exp"] > now

    def test_token_invalid_with_wrong_secret(self, svc):
        from jose import JWTError
        token = svc.create_access_token("user-1", "tenant-a", ["admin"])
        with pytest.raises(JWTError):
            jwt.decode(token, "wrong-secret", algorithms=["HS256"])

    def test_empty_roles_encoded_correctly(self, svc):
        token = svc.create_access_token("user-1", "tenant-a", [])
        payload = jwt.decode(token, "test-secret-key-unit", algorithms=["HS256"])
        assert payload["roles"] == []
