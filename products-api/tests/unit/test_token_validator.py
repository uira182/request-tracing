import os
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from jose import jwt

from app.infrastructure.security.token_validator import TokenValidator


SECRET = "test-secret-key-unit"


def _make_token(payload_override=None, secret=SECRET):
    base = {
        "sub": "user-id-1",
        "tenant_id": "tenant-a",
        "roles": ["admin"],
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
    }
    if payload_override:
        base.update(payload_override)
    return jwt.encode(base, secret, algorithm="HS256")


@pytest.fixture
def validator():
    os.environ["AUTH_SECRET_KEY"] = SECRET
    return TokenValidator()


@pytest.mark.unit
class TestTokenValidatorValidate:
    def test_returns_auth_context_for_valid_token(self, validator):
        token = _make_token()
        ctx = validator.validate(token)

        assert ctx.user_id == "user-id-1"
        assert ctx.tenant_id == "tenant-a"
        assert ctx.roles == ["admin"]

    def test_auth_context_roles_as_strings(self, validator):
        token = _make_token({"roles": ["admin", "viewer"]})
        ctx = validator.validate(token)
        assert all(isinstance(r, str) for r in ctx.roles)

    def test_raises_401_for_expired_token(self, validator):
        token = _make_token({
            "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp())
        })
        with pytest.raises(HTTPException) as exc_info:
            validator.validate(token)
        assert exc_info.value.status_code == 401

    def test_raises_401_for_wrong_signature(self, validator):
        token = _make_token(secret="different-secret")
        with pytest.raises(HTTPException) as exc_info:
            validator.validate(token)
        assert exc_info.value.status_code == 401

    def test_raises_401_when_sub_missing(self, validator):
        token = _make_token({"sub": None})
        with pytest.raises(HTTPException) as exc_info:
            validator.validate(token)
        assert exc_info.value.status_code == 401

    def test_raises_401_when_tenant_id_missing(self, validator):
        token = _make_token({"tenant_id": None})
        with pytest.raises(HTTPException) as exc_info:
            validator.validate(token)
        assert exc_info.value.status_code == 401

    def test_raises_401_for_completely_invalid_string(self, validator):
        with pytest.raises(HTTPException) as exc_info:
            validator.validate("not.a.jwt")
        assert exc_info.value.status_code == 401

    def test_empty_roles_list_is_valid(self, validator):
        token = _make_token({"roles": []})
        ctx = validator.validate(token)
        assert ctx.roles == []
