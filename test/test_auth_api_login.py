import uuid
import re

import requests


BASE_URL = "http://localhost:8001"


def test_login_success_returns_token_and_trace_id():
    trace_id = str(uuid.uuid4())
    r = requests.post(
        f"{BASE_URL}/login",
        json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        headers={"X-Trace-Id": trace_id},
        timeout=10,
    )
    assert r.status_code == 200
    assert r.headers.get("X-Trace-Id") == trace_id
    assert re.fullmatch(r"[0-9a-f]{32}", r.headers.get("X-Otel-Trace-Id", ""))
    payload = r.json()
    assert payload["token_type"] == "bearer"
    assert isinstance(payload["access_token"], str) and len(payload["access_token"]) > 10
    assert payload["tenant_id"] == "tenant-a"
    assert "admin" in payload["roles"]


def test_login_invalid_password_is_401_and_trace_id_propagates():
    trace_id = str(uuid.uuid4())
    r = requests.post(
        f"{BASE_URL}/login",
        json={"email": "user@tenant-a.com", "password": "wrong"},
        headers={"X-Trace-Id": trace_id},
        timeout=10,
    )
    assert r.status_code == 401
    assert r.headers.get("X-Trace-Id") == trace_id
    assert re.fullmatch(r"[0-9a-f]{32}", r.headers.get("X-Otel-Trace-Id", ""))

