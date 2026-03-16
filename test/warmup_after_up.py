import time
import uuid

import requests


AUTH_URL = "http://localhost:8001/login"
PRODUCTS_URL = "http://localhost:8002/products"
JAEGER_SERVICES_URL = "http://localhost:16686/api/services"


def wait_until_ready(url: str, method: str = "GET", timeout_seconds: int = 120) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            if method == "POST":
                r = requests.post(
                    url,
                    json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
                    headers={"X-Trace-Id": str(uuid.uuid4())},
                    timeout=5,
                )
            else:
                r = requests.get(url, timeout=5)
            if r.status_code < 500:
                return True
        except Exception:
            pass
        time.sleep(2)
    return False


def warmup_tracing(calls: int = 8) -> None:
    for _ in range(calls):
        trace_id = str(uuid.uuid4())
        login = requests.post(
            AUTH_URL,
            json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
            headers={"X-Trace-Id": trace_id},
            timeout=10,
        )
        if not login.ok:
            continue
        token = login.json().get("access_token", "")
        if not token:
            continue
        requests.get(
            PRODUCTS_URL,
            headers={"Authorization": f"Bearer {token}", "X-Trace-Id": str(uuid.uuid4())},
            timeout=10,
        )
        time.sleep(0.2)


def wait_services_in_jaeger(timeout_seconds: int = 120) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            data = requests.get(JAEGER_SERVICES_URL, timeout=5).json().get("data", [])
            if "auth-api" in data and "products-api" in data:
                return True
        except Exception:
            pass
        time.sleep(2)
    return False


def main() -> int:
    print("Aguardando APIs ficarem prontas...")
    if not wait_until_ready(AUTH_URL, method="POST"):
        print("Auth API nao ficou pronta no tempo esperado.")
        return 1
    if not wait_until_ready(PRODUCTS_URL):
        print("Products API nao ficou pronta no tempo esperado.")
        return 1
    print("Gerando trafego inicial para popular Jaeger e SPM...")
    warmup_tracing()
    print("Aguardando services aparecerem no Jaeger...")
    if wait_services_in_jaeger():
        print("Warmup concluido: auth-api e products-api disponiveis no Jaeger.")
        return 0
    print("Warmup parcial: APIs prontas, mas services ainda nao visiveis no Jaeger.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

