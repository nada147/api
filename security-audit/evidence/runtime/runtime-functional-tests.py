"""Parcours fonctionnels de non-regression (laboratoire local uniquement).

Cible uniquement 127.0.0.1/localhost. Comptes fictifs crees a la volee,
donnees synthetiques, aucun secret imprime.
"""

import argparse
import json
import quopri
import re
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[3]
CA_PATH = ROOT / "deploy" / "docker" / "certs" / "ca.crt"


def message_body(item: dict) -> str:
    """Corps du message MailHog, avec repli sur le message brut (quoted-printable)."""
    content = item.get("Content", {}) or {}
    body = content.get("Body", "") or ""
    if body:
        return body
    raw = (item.get("Raw", {}) or {}).get("Data", "") or ""
    headers, _, raw_body = raw.partition("\r\n\r\n")
    if not raw_body:
        headers, _, raw_body = raw.partition("\n\n")
    if "quoted-printable" in headers.lower():
        try:
            return quopri.decodestring(raw_body.encode("utf-8", "replace")).decode(
                "utf-8", "replace"
            )
        except Exception:
            return raw_body
    return raw_body


class Functional:
    def __init__(self, args):
        self.args = args
        self.base = args.base_url.rstrip("/")
        self.https = args.https_url.rstrip("/")
        self.ca = args.ca_cert
        self.session = requests.Session()
        self.results = []

    def call(self, base, method, path, token=None, body=None, **kwargs):
        headers = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if body is not None:
            headers["Content-Type"] = "application/json"
        verify = self.ca if base.startswith("https") else False
        return self.session.request(
            method,
            base + path,
            json=body if body is not None else None,
            headers=headers,
            timeout=25,
            allow_redirects=False,
            verify=verify,
            **kwargs,
        )

    def record(self, test_id, description, expected, response, ok, detail=""):
        status = response.status_code if response is not None else None
        self.results.append(
            {
                "id": test_id,
                "description": description,
                "expected_after": expected,
                "http_status": status,
                "verdict": "PASS" if ok else "FAIL",
                "detail": detail,
            }
        )
        print(f"{test_id}: verdict={'PASS' if ok else 'FAIL'} status={status} {detail}".strip())

    def fetch_vehicle(self, email):
        url = (self.args.mailhog_url or "").rstrip("/")
        for _ in range(12):
            try:
                items = self.session.get(url + "/api/v2/messages?limit=100", timeout=10).json().get("items", [])
            except Exception:
                time.sleep(1)
                continue
            for item in items:
                content = item.get("Content", {})
                body = message_body(item)
                headers = content.get("Headers", {}) or {}
                recipients = " ".join(str(v) for v in headers.get("To", []) if v)
                if email not in body and email not in recipients:
                    continue
                vin = re.search(r"VIN:(?:<[^>]*>|\s)*([A-Z0-9]{17})", body)
                pin = re.search(r"Pincode:(?:<[^>]*>|\s)*(\d{4,8})", body)
                if vin and pin:
                    return vin.group(1), pin.group(1)
            time.sleep(1)
        return None

    def run(self):
        suffix = uuid.uuid4().hex[:10]
        email = f"rt-reg-{suffix}@example.test"
        password = "Reg!" + uuid.uuid4().hex[:20]
        account = {
            "name": "Runtime Regression",
            "email": email,
            "number": "20" + str(10000000 + int(suffix[:6], 16) % 80000000),
            "password": password,
        }

        # REG-01 inscription
        signup = self.call(self.base, "POST", "/identity/api/auth/signup", body=account)
        self.record("REG-01", "Inscription", "200", signup, signup.status_code == 200)

        # REG-02 connexion et JWT
        login = self.call(
            self.base, "POST", "/identity/api/auth/login",
            body={"email": email, "password": password},
        )
        token = None
        if login.status_code == 200:
            try:
                token = login.json().get("token")
            except Exception:
                token = None
        self.record(
            "REG-02", "Connexion et JWT", "200 + jeton", login,
            login.status_code == 200 and bool(token),
            detail=f"jeton_present={bool(token)}",
        )
        if not token:
            for test_id, desc in (
                ("REG-03", "Tableau de bord"),
                ("REG-04", "Gestion des vehicules"),
                ("REG-05", "Consultation des produits"),
                ("REG-06", "Gestion des commandes"),
                ("REG-07", "Publications et commentaires"),
                ("REG-08", "Parcours mecanicien"),
            ):
                self.results.append(
                    {
                        "id": test_id,
                        "description": desc,
                        "expected_after": "200",
                        "http_status": None,
                        "verdict": "NOT RUN",
                        "detail": "Connexion impossible",
                    }
                )
            return

        # REG-03 tableau de bord
        dash = self.call(self.base, "GET", "/identity/api/v2/user/dashboard", token=token)
        dash_ok = dash.status_code == 200 and "email" in dash.text
        self.record("REG-03", "Tableau de bord", "200 + donnees du compte", dash, dash_ok)

        # REG-04 vehicules
        resend = self.call(self.base, "POST", "/identity/api/v2/vehicle/resend_email", token=token)
        vin = None
        pincode = None
        if resend.status_code == 200:
            found = self.fetch_vehicle(email)
            if found:
                vin, pincode = found
        added = None
        vehicles = None
        vehicles_ok = False
        if vin:
            added = self.call(
                self.base, "POST", "/identity/api/v2/vehicle/add_vehicle",
                token=token, body={"vin": vin, "pincode": pincode},
            )
            vehicles = self.call(self.base, "GET", "/identity/api/v2/vehicle/vehicles", token=token)
            vehicles_ok = (
                added.status_code == 200
                and vehicles.status_code == 200
                and vin in vehicles.text
            )
        self.record(
            "REG-04", "Gestion des vehicules", "200 sur operations du proprietaire",
            added or resend, vehicles_ok,
            detail=f"resend={resend.status_code} vehicule_ajoute={added.status_code if added is not None else None} liste_http={vehicles.status_code if vehicles is not None else None}",
        )

        # REG-05 produits
        products = self.call(self.base, "GET", "/workshop/api/shop/products?limit=10&offset=0", token=token)
        product_id = None
        if products.status_code == 200:
            try:
                items = products.json().get("products", [])
                if items:
                    product_id = items[0].get("id")
            except Exception:
                pass
        self.record(
            "REG-05", "Consultation des produits", "200 + catalogue",
            products, products.status_code == 200 and product_id is not None,
            detail=f"produit_trouve={product_id is not None}",
        )

        # REG-06 commandes
        if product_id is not None:
            created = self.call(
                self.base, "POST", "/workshop/api/shop/orders",
                token=token, body={"product_id": product_id, "quantity": 1},
            )
            order_id = None
            if created.status_code == 200:
                try:
                    order_id = created.json().get("id")
                except Exception:
                    pass
            details = None
            listing = None
            updated = None
            returned = None
            orders_ok = False
            if order_id is not None:
                details = self.call(self.base, "GET", f"/workshop/api/shop/orders/{order_id}", token=token)
                listing = self.call(self.base, "GET", "/workshop/api/shop/orders/all", token=token)
                updated = self.call(
                    self.base, "PUT", f"/workshop/api/shop/orders/{order_id}",
                    token=token, body={"quantity": 2},
                )
                returned = self.call(
                    self.base, "POST", f"/workshop/api/shop/orders/return_order?order_id={order_id}",
                    token=token,
                )
                orders_ok = (
                    created.status_code == 200
                    and details.status_code == 200
                    and listing.status_code == 200
                    and updated.status_code == 200
                    and returned.status_code == 200
                )
            self.record(
                "REG-06", "Gestion des commandes", "200 sur les operations du compte",
                created, orders_ok,
                detail=(
                    f"creation={created.status_code} detail={details.status_code if details else None} "
                    f"liste={listing.status_code if listing else None} maj={updated.status_code if updated else None} "
                    f"retour={returned.status_code if returned else None}"
                ),
            )
        else:
            self.record("REG-06", "Gestion des commandes", "200", products, False,
                        detail="Aucun produit disponible")

        # REG-07 community
        title = f"Runtime regression {uuid.uuid4().hex[:12]}"
        created_post = self.call(
            self.base, "POST", "/community/api/v2/community/posts", token=token,
            body={"title": title, "content": "Fixture locale de non-regression."},
        )
        recent = self.call(
            self.base, "GET", "/community/api/v2/community/posts/recent?limit=10&offset=0",
            token=token,
        )
        posts_ok = (
            created_post.status_code == 200
            and recent.status_code == 200
            and title in recent.text
        )
        self.record(
            "REG-07", "Publications et commentaires", "200 sur creation/lecture",
            created_post, posts_ok, detail=f"lecture={recent.status_code}",
        )

        # REG-08 parcours mecanicien (callback interne)
        if vin:
            contact = self.call(
                self.base, "POST", "/workshop/api/merchant/contact_mechanic", token=token,
                body={
                    "mechanic_api": "https://localhost:8000/workshop/api/mechanic/receive_report",
                    "repeat_request_if_failed": False,
                    "number_of_repeats": 1,
                    "mechanic_code": "TRAC_JHN",
                    "vin": vin,
                    "problem_details": "Runtime regression fixture",
                },
            )
            report_id = None
            if contact.status_code == 200:
                try:
                    payload = contact.json().get("response_from_mechanic_api", {})
                    if isinstance(payload, dict) and payload.get("sent"):
                        report_id = payload.get("id")
                except Exception:
                    report_id = None
            requests_list = self.call(
                self.base, "GET", f"/workshop/api/merchant/service_requests/{vin}", token=token
            )
            owns_report = (
                requests_list.status_code == 200
                and report_id is not None
                and str(report_id) in requests_list.text
            )
            self.record(
                "REG-08", "Parcours mecanicien", "200 pour proprietaire / mecanisme interne",
                contact, contact.status_code == 200 and report_id is not None and owns_report,
                detail=f"id_demande={report_id} liste_proprietaire={requests_list.status_code}",
            )
        else:
            self.record("REG-08", "Parcours mecanicien", "200", None, False,
                        detail="Vehicule fictif indisponible")

        # REG-09 communications entre microservices
        health_http = self.call(self.base, "GET", "/health")
        health_https = self.call(self.https, "GET", "/health")
        identity_health = self.call(self.base, "GET", "/identity/health_check")
        workshop_health = self.call(self.base, "GET", "/workshop/health_check/")
        community_health = self.call(
            self.base, "GET", "/community/api/v2/community/posts/recent?limit=1&offset=0", token=token
        )
        inter_ok = (
            health_http.status_code == 200
            and health_https.status_code == 200
            and identity_health.status_code == 200
            and workshop_health.status_code == 200
            and community_health.status_code == 200
        )
        self.record(
            "REG-09", "Communications entre microservices (Web, Identity, Workshop, Community, HTTPS local)",
            "healthchecks et appels internes OK",
            health_https, inter_ok,
            detail=(
                f"http={health_http.status_code} https={health_https.status_code} "
                f"identity={identity_health.status_code} workshop={workshop_health.status_code} "
                f"community={community_health.status_code}"
            ),
        )

    def summary(self):
        counts = {}
        for item in self.results:
            counts[item["verdict"]] = counts.get(item["verdict"], 0) + 1
        return {
            "label": self.args.label,
            "mode": self.args.mode,
            "base_url": self.base,
            "https_url": self.https,
            "counts": counts,
        }


def main():
    parser = argparse.ArgumentParser(description="Parcours fonctionnels locaux crAPI.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8888")
    parser.add_argument("--https-url", default="https://localhost:8443")
    parser.add_argument("--mailhog-url", default="http://127.0.0.1:8025")
    parser.add_argument("--ca-cert", default=str(CA_PATH))
    parser.add_argument("--label", default="local")
    parser.add_argument("--mode", choices=["before", "after"], default="after")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    for target in (urlparse(args.base_url).hostname, urlparse(args.https_url).hostname):
        if target not in {"localhost", "127.0.0.1"}:
            parser.error("Only localhost or 127.0.0.1 targets are allowed.")

    requests.packages.urllib3.disable_warnings()
    runner = Functional(args)
    runner.run()
    output = {"summary": runner.summary(), "tests": runner.results}
    text = json.dumps(output, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    print(json.dumps(output["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
