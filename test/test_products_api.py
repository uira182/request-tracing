import uuid
import re

import requests


AUTH_URL = "http://localhost:8001"
PRODUCTS_URL = "http://localhost:8002"


def login_get_token(trace_id: str) -> str:
    r = requests.post(
        f"{AUTH_URL}/login",
        json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        headers={"X-Trace-Id": trace_id},
        timeout=10,
    )
    assert r.status_code == 200
    return r.json()["access_token"]


def test_list_products_requires_auth():
    trace_id = str(uuid.uuid4())
    r = requests.get(f"{PRODUCTS_URL}/products", headers={"X-Trace-Id": trace_id}, timeout=10)
    assert r.status_code == 401
    assert r.headers.get("X-Trace-Id") == trace_id
    assert re.fullmatch(r"[0-9a-f]{32}", r.headers.get("X-Otel-Trace-Id", ""))


def test_list_products_returns_20_and_trace_id_propagates():
    trace_id = str(uuid.uuid4())
    token = login_get_token(trace_id=trace_id)
    r = requests.get(
        f"{PRODUCTS_URL}/products",
        headers={"Authorization": f"Bearer {token}", "X-Trace-Id": trace_id},
        timeout=10,
    )
    assert r.status_code == 200
    assert r.headers.get("X-Trace-Id") == trace_id
    assert re.fullmatch(r"[0-9a-f]{32}", r.headers.get("X-Otel-Trace-Id", ""))
    payload = r.json()
    assert "items" in payload
    assert len(payload["items"]) == 20
    assert all("id" in p and "name" in p for p in payload["items"])


def test_download_product_returns_text_file_and_trace_id():
    trace_id = str(uuid.uuid4())
    token = login_get_token(trace_id=trace_id)
    r = requests.get(
        f"{PRODUCTS_URL}/products",
        headers={"Authorization": f"Bearer {token}", "X-Trace-Id": trace_id},
        timeout=10,
    )
    product_id = r.json()["items"][0]["id"]
    r2 = requests.get(
        f"{PRODUCTS_URL}/products/{product_id}/download",
        headers={"Authorization": f"Bearer {token}", "X-Trace-Id": trace_id},
        timeout=10,
    )
    assert r2.status_code == 200
    assert r2.headers.get("X-Trace-Id") == trace_id
    assert re.fullmatch(r"[0-9a-f]{32}", r2.headers.get("X-Otel-Trace-Id", ""))
    assert "attachment" in (r2.headers.get("Content-Disposition") or "")
    assert r2.headers.get("Content-Type", "").startswith("text/plain")
    assert "product_id=" in r2.text

