"""
End-to-end integration tests.
Requires the full Docker environment running (run up.bat first).
"""
import re
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

import pytest
import requests

AUTH_URL = "http://localhost:8001"
PRODUCTS_URL = "http://localhost:8002"

VALID_EMAIL = "user@tenant-a.com"
VALID_PASSWORD = "AdminTenantA123"
TRACE_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _new_trace_id() -> str:
    return str(uuid.uuid4())


@pytest.fixture(scope="module")
def auth_token():
    r = requests.post(
        f"{AUTH_URL}/login",
        json={"email": VALID_EMAIL, "password": VALID_PASSWORD},
        headers={"X-Trace-Id": _new_trace_id()},
        timeout=10,
    )
    assert r.status_code == 200, f"Login failed during fixture setup: {r.text}"
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def first_product_id(auth_token):
    r = requests.get(
        f"{PRODUCTS_URL}/products",
        headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": _new_trace_id()},
        timeout=10,
    )
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) > 0
    return items[0]["id"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _assert_trace_headers(response, sent_trace_id: str) -> None:
    assert response.headers.get("X-Trace-Id") == sent_trace_id, (
        f"X-Trace-Id mismatch: expected {sent_trace_id}, "
        f"got {response.headers.get('X-Trace-Id')}"
    )
    otel_id = response.headers.get("X-Otel-Trace-Id", "")
    assert TRACE_ID_PATTERN.match(otel_id), (
        f"X-Otel-Trace-Id '{otel_id}' is not a valid 32-char hex trace ID"
    )


# ---------------------------------------------------------------------------
# Auth API - login
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestAuthLogin:
    def test_login_returns_jwt_and_user_info(self):
        trace_id = _new_trace_id()
        r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": VALID_EMAIL, "password": VALID_PASSWORD},
            headers={"X-Trace-Id": trace_id},
            timeout=10,
        )
        assert r.status_code == 200
        body = r.json()
        assert body["token_type"] == "bearer"
        assert isinstance(body["access_token"], str)
        assert len(body["access_token"]) > 20
        assert body["tenant_id"] == "tenant-a"
        assert "admin" in body["roles"]

    def test_login_propagates_trace_headers(self):
        trace_id = _new_trace_id()
        r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": VALID_EMAIL, "password": VALID_PASSWORD},
            headers={"X-Trace-Id": trace_id},
            timeout=10,
        )
        _assert_trace_headers(r, trace_id)

    def test_login_generates_trace_id_when_not_provided(self):
        r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": VALID_EMAIL, "password": VALID_PASSWORD},
            timeout=10,
        )
        assert r.status_code == 200
        assert "X-Trace-Id" in r.headers
        assert len(r.headers["X-Trace-Id"]) > 0

    def test_login_wrong_password_returns_401(self):
        trace_id = _new_trace_id()
        r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": VALID_EMAIL, "password": "wrong-password"},
            headers={"X-Trace-Id": trace_id},
            timeout=10,
        )
        assert r.status_code == 401
        _assert_trace_headers(r, trace_id)

    def test_login_unknown_email_returns_401(self):
        r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": "nobody@tenant-z.com", "password": "any"},
            timeout=10,
        )
        assert r.status_code == 401

    def test_login_invalid_email_format_returns_422(self):
        r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": "not-an-email", "password": "any"},
            timeout=10,
        )
        assert r.status_code == 422

    def test_login_missing_password_returns_422(self):
        r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": VALID_EMAIL},
            timeout=10,
        )
        assert r.status_code == 422

    def test_login_empty_body_returns_422(self):
        r = requests.post(f"{AUTH_URL}/login", json={}, timeout=10)
        assert r.status_code == 422

    @pytest.mark.parametrize("password", ["", " ", "a"])
    def test_login_weak_password_attempts_return_401(self, password):
        r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": VALID_EMAIL, "password": password},
            timeout=10,
        )
        assert r.status_code in (401, 422)

    def test_each_login_produces_unique_trace_id(self):
        ids = set()
        for _ in range(5):
            r = requests.post(
                f"{AUTH_URL}/login",
                json={"email": VALID_EMAIL, "password": VALID_PASSWORD},
                timeout=10,
            )
            assert r.status_code == 200
            ids.add(r.headers.get("X-Trace-Id"))
        assert len(ids) == 5, "Login requests without X-Trace-Id should each get a unique generated ID"


# ---------------------------------------------------------------------------
# Products API - listing
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestProductsList:
    def test_list_products_without_token_returns_401(self):
        trace_id = _new_trace_id()
        r = requests.get(
            f"{PRODUCTS_URL}/products",
            headers={"X-Trace-Id": trace_id},
            timeout=10,
        )
        assert r.status_code == 401
        _assert_trace_headers(r, trace_id)

    def test_list_products_with_invalid_token_returns_401(self):
        trace_id = _new_trace_id()
        r = requests.get(
            f"{PRODUCTS_URL}/products",
            headers={"Authorization": "Bearer invalid.token.value", "X-Trace-Id": trace_id},
            timeout=10,
        )
        assert r.status_code == 401

    def test_list_products_returns_20_items(self, auth_token):
        r = requests.get(
            f"{PRODUCTS_URL}/products",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": _new_trace_id()},
            timeout=10,
        )
        assert r.status_code == 200
        body = r.json()
        assert "items" in body
        assert len(body["items"]) == 20

    def test_list_products_items_have_required_fields(self, auth_token):
        r = requests.get(
            f"{PRODUCTS_URL}/products",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": _new_trace_id()},
            timeout=10,
        )
        for item in r.json()["items"]:
            assert "id" in item
            assert "name" in item
            assert "description" in item

    def test_list_products_propagates_trace_headers(self, auth_token):
        trace_id = _new_trace_id()
        r = requests.get(
            f"{PRODUCTS_URL}/products",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": trace_id},
            timeout=10,
        )
        _assert_trace_headers(r, trace_id)

    def test_list_products_cache_returns_same_data_twice(self, auth_token):
        trace_id = _new_trace_id()
        headers = {"Authorization": f"Bearer {auth_token}", "X-Trace-Id": trace_id}
        r1 = requests.get(f"{PRODUCTS_URL}/products", headers=headers, timeout=10)
        r2 = requests.get(f"{PRODUCTS_URL}/products", headers=headers, timeout=10)
        assert r1.status_code == 200
        assert r2.status_code == 200
        assert r1.json()["items"] == r2.json()["items"]

    def test_list_products_x_otel_trace_ids_differ_per_request(self, auth_token):
        otel_ids = set()
        for _ in range(3):
            r = requests.get(
                f"{PRODUCTS_URL}/products",
                headers={
                    "Authorization": f"Bearer {auth_token}",
                    "X-Trace-Id": _new_trace_id(),
                },
                timeout=10,
            )
            assert r.status_code == 200
            otel_ids.add(r.headers.get("X-Otel-Trace-Id"))
        assert len(otel_ids) == 3, "Each request should produce a unique OTel trace ID"


# ---------------------------------------------------------------------------
# Products API - download
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestProductDownload:
    def test_download_requires_auth(self, first_product_id):
        r = requests.get(
            f"{PRODUCTS_URL}/products/{first_product_id}/download",
            timeout=10,
        )
        assert r.status_code == 401

    def test_download_returns_text_file(self, auth_token, first_product_id):
        trace_id = _new_trace_id()
        r = requests.get(
            f"{PRODUCTS_URL}/products/{first_product_id}/download",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": trace_id},
            timeout=10,
        )
        assert r.status_code == 200
        assert "text/plain" in r.headers.get("Content-Type", "")

    def test_download_has_content_disposition_attachment(self, auth_token, first_product_id):
        r = requests.get(
            f"{PRODUCTS_URL}/products/{first_product_id}/download",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": _new_trace_id()},
            timeout=10,
        )
        assert "attachment" in r.headers.get("Content-Disposition", "")

    def test_download_body_contains_product_and_tenant_info(self, auth_token, first_product_id):
        r = requests.get(
            f"{PRODUCTS_URL}/products/{first_product_id}/download",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": _new_trace_id()},
            timeout=10,
        )
        assert "product_id=" in r.text
        assert "tenant_id=tenant-a" in r.text
        assert "name=" in r.text

    def test_download_propagates_trace_headers(self, auth_token, first_product_id):
        trace_id = _new_trace_id()
        r = requests.get(
            f"{PRODUCTS_URL}/products/{first_product_id}/download",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": trace_id},
            timeout=10,
        )
        _assert_trace_headers(r, trace_id)

    def test_download_unknown_product_returns_404(self, auth_token):
        r = requests.get(
            f"{PRODUCTS_URL}/products/000000000000000000000000/download",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": _new_trace_id()},
            timeout=10,
        )
        assert r.status_code == 404

    @pytest.mark.parametrize("product_idx", [0, 1, 2, 4, 9, 19])
    def test_download_multiple_products_by_index(self, auth_token, product_idx):
        products_r = requests.get(
            f"{PRODUCTS_URL}/products",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": _new_trace_id()},
            timeout=10,
        )
        items = products_r.json()["items"]
        if product_idx >= len(items):
            pytest.skip(f"Product index {product_idx} out of range")
        product_id = items[product_idx]["id"]
        r = requests.get(
            f"{PRODUCTS_URL}/products/{product_id}/download",
            headers={"Authorization": f"Bearer {auth_token}", "X-Trace-Id": _new_trace_id()},
            timeout=10,
        )
        assert r.status_code == 200
        assert "product_id=" in r.text


# ---------------------------------------------------------------------------
# Full flow - login -> list -> download
# ---------------------------------------------------------------------------

@pytest.mark.integration
@pytest.mark.e2e
class TestFullRequestFlow:
    def test_complete_flow_with_shared_trace_id(self):
        """
        Login, list products and download the first product using the same X-Trace-Id.
        All three responses must echo it back.
        """
        trace_id = _new_trace_id()
        headers_no_auth = {"X-Trace-Id": trace_id}

        login_r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": VALID_EMAIL, "password": VALID_PASSWORD},
            headers=headers_no_auth,
            timeout=10,
        )
        assert login_r.status_code == 200
        _assert_trace_headers(login_r, trace_id)
        token = login_r.json()["access_token"]

        headers_auth = {"Authorization": f"Bearer {token}", "X-Trace-Id": trace_id}

        list_r = requests.get(f"{PRODUCTS_URL}/products", headers=headers_auth, timeout=10)
        assert list_r.status_code == 200
        _assert_trace_headers(list_r, trace_id)

        product_id = list_r.json()["items"][0]["id"]
        download_r = requests.get(
            f"{PRODUCTS_URL}/products/{product_id}/download",
            headers=headers_auth,
            timeout=10,
        )
        assert download_r.status_code == 200
        _assert_trace_headers(download_r, trace_id)
        assert "tenant_id=tenant-a" in download_r.text

    def test_each_request_gets_unique_otel_trace_id(self):
        """
        Even with the same X-Trace-Id, each HTTP request has its own OTel trace.
        """
        trace_id = _new_trace_id()

        login_r = requests.post(
            f"{AUTH_URL}/login",
            json={"email": VALID_EMAIL, "password": VALID_PASSWORD},
            headers={"X-Trace-Id": trace_id},
            timeout=10,
        )
        token = login_r.json()["access_token"]
        list_r = requests.get(
            f"{PRODUCTS_URL}/products",
            headers={"Authorization": f"Bearer {token}", "X-Trace-Id": trace_id},
            timeout=10,
        )

        login_otel = login_r.headers.get("X-Otel-Trace-Id")
        list_otel = list_r.headers.get("X-Otel-Trace-Id")
        assert login_otel != list_otel, (
            "Each request must produce a distinct OTel trace ID"
        )

    def test_concurrent_requests_do_not_mix_trace_ids(self):
        """
        Multiple parallel requests must each echo back their own X-Trace-Id.
        """
        def _do_login(trace_id):
            r = requests.post(
                f"{AUTH_URL}/login",
                json={"email": VALID_EMAIL, "password": VALID_PASSWORD},
                headers={"X-Trace-Id": trace_id},
                timeout=10,
            )
            return trace_id, r

        trace_ids = [_new_trace_id() for _ in range(8)]
        results = {}
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(_do_login, tid): tid for tid in trace_ids}
            for future in as_completed(futures):
                tid, response = future.result()
                results[tid] = response

        for tid, response in results.items():
            assert response.status_code == 200
            assert response.headers.get("X-Trace-Id") == tid, (
                f"Response echoed wrong X-Trace-Id: expected {tid}, "
                f"got {response.headers.get('X-Trace-Id')}"
            )
