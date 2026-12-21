import argparse
import json
import secrets
import ssl
import uuid
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CA = ROOT / "deploy" / "docker" / "certs" / "ca.crt"


def request_json(base_url, path, method="GET", body=None, token=None, context=None):
    headers = {}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(
        base_url.rstrip("/") + path,
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urlopen(request, context=context, timeout=20) as response:
            status = response.status
            payload = response.read()
    except HTTPError as error:
        print(f"{method} {path}: HTTP {error.code}")
        raise

    print(f"{method} {path}: HTTP {status}")
    return status, json.loads(payload) if payload else {}


def main():
    parser = argparse.ArgumentParser(
        description="Run legitimate flows against the isolated local secure stack."
    )
    parser.add_argument("--base-url", default="http://localhost:8889")
    parser.add_argument("--https-url", default="https://localhost:8444")
    parser.add_argument("--ca-cert", type=Path, default=DEFAULT_CA)
    args = parser.parse_args()

    for base_url in (args.base_url, args.https_url):
        if urlparse(base_url).hostname not in {"localhost", "127.0.0.1"}:
            parser.error("Only localhost or 127.0.0.1 targets are allowed.")

    tls_context = ssl.create_default_context(cafile=str(args.ca_cert))
    request_json(args.base_url, "/health")
    request_json(args.https_url, "/health", context=tls_context)

    email = f"secure-validation-{uuid.uuid4().hex}@example.test"
    password = secrets.token_urlsafe(24)
    account = {
        "name": "Secure Validation",
        "email": email,
        "number": str(2025550000 + secrets.randbelow(999999)),
        "password": password,
    }
    request_json(args.base_url, "/identity/api/auth/signup", "POST", account)
    _, login = request_json(
        args.base_url,
        "/identity/api/auth/login",
        "POST",
        {"email": email, "password": password},
    )
    token = login.get("token")
    if not token:
        raise RuntimeError("Login succeeded without returning a JWT.")

    request_json(
        args.base_url, "/identity/api/v2/user/dashboard", token=token
    )
    _, products_result = request_json(
        args.base_url,
        "/workshop/api/shop/products?limit=10&offset=0",
        token=token,
    )
    products = products_result.get("products", [])
    product = next(
        (item for item in products if float(item.get("price", 0)) <= 1000),
        None,
    )
    if not product or "id" not in product:
        raise RuntimeError("No seeded product suitable for a test order was returned.")

    _, order = request_json(
        args.base_url,
        "/workshop/api/shop/orders",
        "POST",
        {"product_id": product["id"], "quantity": 1},
        token,
    )
    if "id" not in order:
        raise RuntimeError("Order creation did not return an order ID.")
    _, order_details = request_json(
        args.base_url,
        f"/workshop/api/shop/orders/{order['id']}",
        token=token,
    )
    if not order_details.get("payment"):
        raise RuntimeError("Order lookup returned no simulated payment response.")

    request_json(
        args.base_url,
        "/community/api/v2/community/posts/recent?limit=10&offset=0",
        token=token,
    )
    title = f"Secure validation {uuid.uuid4().hex[:12]}"
    request_json(
        args.base_url,
        "/community/api/v2/community/posts",
        "POST",
        {"title": title, "content": "Fictional local integration-test data."},
        token,
    )
    request_json(
        args.base_url,
        "/community/api/v2/community/posts/recent?limit=10&offset=0",
        token=token,
    )
    print("Functional validation completed; credentials and JWT were not recorded.")


if __name__ == "__main__":
    main()
