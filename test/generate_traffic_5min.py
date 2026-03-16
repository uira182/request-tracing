import random
import time
import uuid

import requests


AUTH_URL = "http://localhost:8001"
PRODUCTS_URL = "http://localhost:8002"


def new_trace_id() -> str:
    return str(uuid.uuid4())


def login(session: requests.Session, trace_id: str) -> str:
    r = session.post(
        f"{AUTH_URL}/login",
        json={"email": "user@tenant-a.com", "password": "AdminTenantA123"},
        headers={"X-Trace-Id": trace_id},
        timeout=10,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def list_products(session: requests.Session, token: str, trace_id: str) -> list[dict]:
    r = session.get(
        f"{PRODUCTS_URL}/products",
        headers={"Authorization": f"Bearer {token}", "X-Trace-Id": trace_id},
        timeout=10,
    )
    r.raise_for_status()
    return r.json()["items"]


def download_product(session: requests.Session, token: str, product_id: str, trace_id: str) -> None:
    r = session.get(
        f"{PRODUCTS_URL}/products/{product_id}/download",
        headers={"Authorization": f"Bearer {token}", "X-Trace-Id": trace_id},
        timeout=10,
    )
    r.raise_for_status()


def run(duration_seconds: int = 300, min_sleep_ms: int = 50, max_sleep_ms: int = 200) -> None:
    start = time.time()
    end = start + duration_seconds
    session = requests.Session()

    token = None
    products_cache: list[dict] = []
    ok = 0
    fail = 0

    while time.time() < end:
        trace_id = new_trace_id()
        try:
            if token is None or random.random() < 0.05:
                token = login(session, trace_id)
                products_cache = []

            if not products_cache or random.random() < 0.2:
                products_cache = list_products(session, token, trace_id)

            if products_cache:
                product = random.choice(products_cache)
                if random.random() < 0.6:
                    download_product(session, token, product["id"], trace_id)

            ok += 1
        except Exception:
            fail += 1
            token = None
            products_cache = []

        if (ok + fail) % 25 == 0:
            elapsed = int(time.time() - start)
            remaining = max(0, duration_seconds - elapsed)
            print(f"elapsed_s={elapsed} remaining_s={remaining} ok={ok} fail={fail}")

        time.sleep(random.randint(min_sleep_ms, max_sleep_ms) / 1000.0)

    elapsed = int(time.time() - start)
    print(f"done elapsed_s={elapsed} ok={ok} fail={fail}")


if __name__ == "__main__":
    run()

