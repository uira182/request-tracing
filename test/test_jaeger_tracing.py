import re
import time
import uuid

import requests


AUTH_URL = "http://localhost:8001"
PRODUCTS_URL = "http://localhost:8002"
JAEGER_URL = "http://localhost:16686"


def _has_x_trace_tag(trace_payload: dict, x_trace_id: str) -> bool:
    for span in trace_payload.get("spans", []):
        for tag in span.get("tags", []):
            if tag.get("key") == "x_trace_id" and tag.get("value") == x_trace_id:
                return True
    return False


def _wait_trace_in_jaeger(service: str, otel_trace_id: str, x_trace_id: str, timeout_s: int = 30) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        r = requests.get(
            f"{JAEGER_URL}/api/traces",
            params={"service": service, "lookback": "1h", "limit": "50"},
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json().get("data", [])
            for trace_payload in data:
                if trace_payload.get("traceID") == otel_trace_id and _has_x_trace_tag(
                    trace_payload, x_trace_id
                ):
                    return True
        time.sleep(1)
    return False


def test_jaeger_has_login_trace_with_x_trace_id_tag():
    x_trace_id = str(uuid.uuid4())
    r = requests.post(
        f"{AUTH_URL}/login",
        json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        headers={"X-Trace-Id": x_trace_id},
        timeout=10,
    )
    assert r.status_code == 200
    otel_trace_id = r.headers.get("X-Otel-Trace-Id", "")
    assert re.fullmatch(r"[0-9a-f]{32}", otel_trace_id)
    assert _wait_trace_in_jaeger("auth-api", otel_trace_id, x_trace_id)


def test_jaeger_has_products_trace_with_x_trace_id_tag():
    x_trace_id = str(uuid.uuid4())
    login = requests.post(
        f"{AUTH_URL}/login",
        json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        headers={"X-Trace-Id": x_trace_id},
        timeout=10,
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    products = requests.get(
        f"{PRODUCTS_URL}/products",
        headers={"Authorization": f"Bearer {token}", "X-Trace-Id": x_trace_id},
        timeout=10,
    )
    assert products.status_code == 200
    otel_trace_id = products.headers.get("X-Otel-Trace-Id", "")
    assert re.fullmatch(r"[0-9a-f]{32}", otel_trace_id)
    assert _wait_trace_in_jaeger("products-api", otel_trace_id, x_trace_id)

