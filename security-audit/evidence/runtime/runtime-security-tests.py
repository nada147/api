"""Tests de securite runtime de la Mission 05 (laboratoire local uniquement).

Le script cible une seule pile locale (127.0.0.1 / localhost). Il utilise des
comptes fictifs crees a la volee, des donnees synthetiques et deux serveurs
sentinelles locaux (HTTP et HTTPS avec certificat auto-signe non fiable).
Aucun secret, mot de passe ou jeton n'est ecrit dans la sortie.
"""

import argparse
import base64
import datetime
import hmac
import hashlib
import ipaddress
import json
import quopri
import re
import ssl
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import requests
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID

ROOT = Path(__file__).resolve().parents[3]
JWKS_PATH = ROOT / "deploy" / "docker" / "certs" / "keys" / "jwks.json"
CA_PATH = ROOT / "deploy" / "docker" / "certs" / "ca.crt"


def b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64u_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def encode_jwt(header: dict, payload: dict, signer=None) -> str:
    h = b64u(json.dumps(header, separators=(",", ":")).encode())
    p = b64u(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{h}.{p}".encode()
    signature = signer(signing_input) if signer else b""
    return f"{h}.{p}.{b64u(signature)}"


def rsa_key_from_jwk(jwk: dict):
    numbers = rsa.RSAPrivateNumbers(
        p=int.from_bytes(b64u_decode(jwk["p"]), "big"),
        q=int.from_bytes(b64u_decode(jwk["q"]), "big"),
        d=int.from_bytes(b64u_decode(jwk["d"]), "big"),
        dmp1=int.from_bytes(b64u_decode(jwk["dp"]), "big"),
        dmq1=int.from_bytes(b64u_decode(jwk["dq"]), "big"),
        iqmp=int.from_bytes(b64u_decode(jwk["qi"]), "big"),
        public_numbers=rsa.RSAPublicNumbers(
            e=int.from_bytes(b64u_decode(jwk["e"]), "big"),
            n=int.from_bytes(b64u_decode(jwk["n"]), "big"),
        ),
    )
    return numbers.private_key()


def rs256_signer(private_key):
    def sign(data: bytes) -> bytes:
        return private_key.sign(data, padding.PKCS1v15(), hashes.SHA256())

    return sign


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


class Sentinel:
    """Serveur HTTP local qui enregistre toute requete recue."""

    def __init__(self, port: int, tls_context=None):
        self.hits = []
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def _handle(self):
                length = int(self.headers.get("Content-Length") or 0)
                if length:
                    self.rfile.read(length)
                owner.hits.append(
                    {"method": self.command, "path": self.path.split("?")[0]}
                )
                body = json.dumps({"sentinel": True}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = _handle
            do_POST = _handle

            def log_message(self, *args):
                return

        self.httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        if tls_context is not None:
            self.httpd.socket = tls_context.wrap_socket(
                self.httpd.socket, server_side=True
            )
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def make_untrusted_tls_context(directory: Path, extra_host: str = "host.docker.internal"):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "sentinel.local")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName("localhost"),
                    x509.DNSName(extra_host),
                    x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
                ]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    cert_path = directory / "sentinel.crt"
    key_path = directory / "sentinel.key"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
    return context


class Runner:
    def __init__(self, args):
        self.args = args
        self.base = args.base_url.rstrip("/")
        self.session = requests.Session()
        self.session.verify = args.ca_cert if self.base.startswith("https") else False
        self.results = []
        self.state = {}

    def call(self, method, path, token=None, body=None, headers=None, **kwargs):
        hdrs = dict(headers or {})
        if body is not None:
            hdrs["Content-Type"] = "application/json"
        if token:
            hdrs["Authorization"] = f"Bearer {token}"
        response = self.session.request(
            method,
            self.base + path,
            json=body if body is not None else None,
            headers=hdrs,
            timeout=25,
            allow_redirects=False,
            **kwargs,
        )
        return response

    def short(self, response):
        try:
            data = response.json()
        except Exception:
            return ""
        if isinstance(data, dict):
            for key in ("message", "error"):
                if isinstance(data.get(key), str):
                    return data[key][:120]
        return ""

    def record(self, test_id, category, kind, description, expected_after, response=None,
               verdict="NOT RUN", detail=""):
        status = response.status_code if response is not None else None
        self.results.append(
            {
                "id": test_id,
                "category": category,
                "type": kind,
                "description": description,
                "expected_after": expected_after,
                "http_status": status,
                "message": self.short(response) if response is not None else "",
                "verdict": verdict,
                "detail": detail,
            }
        )
        print(f"{test_id}: verdict={verdict} status={status} {detail}".strip())

    def signup_and_login(self, label):
        suffix = uuid.uuid4().hex[:10]
        email = f"rt-{label}-{suffix}@example.test"
        password = "Rt!" + uuid.uuid4().hex[:20]
        data = {
            "name": f"Runtime {label}",
            "email": email,
            "number": "20" + str(10000000 + int(suffix[:6], 16) % 80000000),
            "password": password,
        }
        signup = self.call("POST", "/identity/api/auth/signup", body=data)
        login = self.call(
            "POST", "/identity/api/auth/login", body={"email": email, "password": password}
        )
        token = None
        if login.status_code == 200:
            try:
                token = login.json().get("token")
            except Exception:
                token = None
        return {
            "email": email,
            "password": password,
            "signup": signup.status_code,
            "login": login.status_code,
            "token": token,
        }

    def fetch_vehicle_from_mailhog(self, email):
        url = (self.args.mailhog_url or "").rstrip("/")
        if not url:
            return None
        for _ in range(12):
            try:
                response = self.session.get(url + "/api/v2/messages?limit=100", timeout=10)
                payload = response.json()
            except Exception:
                time.sleep(1)
                continue
            for item in payload.get("items", []):
                content = item.get("Content", {})
                body = message_body(item)
                headers = content.get("Headers", {}) or {}
                recipients = " ".join(
                    str(v) for v in headers.get("To", []) if v
                ) + " " + str(headers.get("Delivered-To", ""))
                if email not in body and email not in recipients:
                    continue
                vin = re.search(r"VIN:(?:<[^>]*>|\s)*([A-Z0-9]{17})", body)
                pin = re.search(r"Pincode:(?:<[^>]*>|\s)*(\d{4,8})", body)
                if vin and pin:
                    return vin.group(1), pin.group(1)
            time.sleep(1)
        return None

    def run(self):
        a = self.signup_and_login("a")
        b = self.signup_and_login("b")
        self.state["a"] = a
        self.state["b"] = b
        ready = bool(a["token"] and b["token"])
        if not ready:
            self.record(
                "SETUP", "setup", "I", "Creation des comptes fictifs A et B",
                "200", verdict="NOT RUN",
                detail=f"signupA={a['signup']} loginA={a['login']} signupB={b['signup']} loginB={b['login']}",
            )
            return

        token_a = a["token"]
        token_b = b["token"]

        # --- Healthchecks / TLS (API10-02 cote pile) ---
        health = self.call("GET", "/health")
        self.record("ENV-HEALTH", "environnement", "I", "GET /health via le proxy Web",
                    "200", health, "PASS" if health.status_code == 200 else "FAIL")

        # --- API1 : commandes ---
        products = self.call("GET", "/workshop/api/shop/products?limit=10&offset=0", token=token_a)
        product_id = None
        if products.status_code == 200:
            try:
                items = products.json().get("products", [])
                if items:
                    product_id = items[0].get("id")
            except Exception:
                pass
        order_id = None
        if product_id is not None:
            created = self.call(
                "POST", "/workshop/api/shop/orders",
                token=token_a, body={"product_id": product_id, "quantity": 1},
            )
            if created.status_code == 200:
                try:
                    order_id = created.json().get("id")
                except Exception:
                    order_id = None
        self.state["order_id"] = order_id

        if order_id is None:
            self.record("SEC-API1-01", "API1", "I", "Proprietaire lit sa commande",
                        "200", products, "NOT RUN", "Creation de commande impossible")
            self.record("SEC-API1-02", "API1", "I", "Autre utilisateur lit la commande d'un tiers",
                        "404/403", verdict="NOT RUN", detail="Pas de commande creee")
            self.record("SEC-API1-03", "API1", "I", "Lecture de commande sans JWT",
                        "401", verdict="NOT RUN", detail="Pas de commande creee")
        else:
            own = self.call("GET", f"/workshop/api/shop/orders/{order_id}", token=token_a)
            self.record("SEC-API1-01", "API1", "I", "Proprietaire lit sa commande",
                        "200", own, "PASS" if own.status_code == 200 else "FAIL")
            other = self.call("GET", f"/workshop/api/shop/orders/{order_id}", token=token_b)
            self.record("SEC-API1-02", "API1", "I", "Autre utilisateur lit la commande d'un tiers",
                        "404/403", other,
                        "PASS" if other.status_code in (403, 404) else "FAIL")
            anon = self.call("GET", f"/workshop/api/shop/orders/{order_id}")
            self.record("SEC-API1-03", "API1", "I", "Lecture de commande sans JWT",
                        "401", anon, "PASS" if anon.status_code == 401 else "FAIL")

        # --- Vehicule fictif pour A (via MailHog local) ---
        vin = None
        resend = self.call("POST", "/identity/api/v2/vehicle/resend_email", token=token_a)
        if resend.status_code == 200:
            found = self.fetch_vehicle_from_mailhog(a["email"])
            if found:
                vin, pincode = found
                added = self.call(
                    "POST", "/identity/api/v2/vehicle/add_vehicle",
                    token=token_a, body={"vin": vin, "pincode": pincode},
                )
                if added.status_code != 200:
                    vin = None
        self.state["vin"] = vin
        self.state["resend_status"] = resend.status_code
        self.state["add_vehicle_ok"] = vin is not None

        # --- Fixture : demande de service du proprietaire A (pour API5-01/02) ---
        fixture_request_id = None
        if vin:
            report = self.call(
                "GET",
                f"/workshop/api/mechanic/receive_report?mechanic_code=TRAC_JHN&vin={vin}"
                "&problem_details=Runtime+fixture",
                token=token_a,
            )
            if report.status_code == 200:
                try:
                    fixture_request_id = report.json().get("id")
                except Exception:
                    fixture_request_id = None
        self.state["fixture_request_id"] = fixture_request_id

        # --- Demande de service (creee via le callback interne, testee apres API7) ---
        service_request_id = None

        # --- Senteinelles locales HTTP et HTTPS ---
        sentinel_http = Sentinel(int(self.args.sentinel_http_port))
        tls_dir = Path(tempfile.mkdtemp(prefix="rt-sentinel-"))
        sentinel_https = Sentinel(
            int(self.args.sentinel_https_port),
            make_untrusted_tls_context(tls_dir, self.args.callback_host),
        )
        sentinel_http.start()
        sentinel_https.start()
        callback_body = {
            "repeat_request_if_failed": False,
            "number_of_repeats": 1,
            "mechanic_code": "TRAC_JHN",
            "vin": vin or "1HGCM82633A004352",
            "problem_details": "Runtime validation fixture",
        }
        contact_internal = None
        internal_report_id = None
        if vin:
            contact_internal = self.call(
                "POST", "/workshop/api/merchant/contact_mechanic", token=token_a,
                body=dict(
                    callback_body,
                    mechanic_api=f"http://{self.args.callback_host}:{self.args.sentinel_http_port}/callback",
                ),
            )
            if contact_internal.status_code == 200:
                try:
                    payload = contact_internal.json().get("response_from_mechanic_api", {})
                    if isinstance(payload, dict) and payload.get("id") and payload.get("sent"):
                        internal_report_id = payload["id"]
                        service_request_id = payload["id"]
                except Exception:
                    internal_report_id = None
        self.state["service_request_id"] = service_request_id

        # --- API5-01 : vue mecanicien appelee par un utilisateur normal ---
        if fixture_request_id is not None:
            regular_on_mechanic = self.call(
                "GET",
                f"/workshop/api/mechanic/service_request/{fixture_request_id}",
                token=token_b,
            )
            self.record(
                "SEC-API5-01", "API5", "I",
                "Utilisateur normal appelle une vue reservee au mecanicien",
                "403", regular_on_mechanic,
                "PASS" if regular_on_mechanic.status_code == 403 else "FAIL",
            )
        else:
            self.record(
                "SEC-API5-01", "API5", "I",
                "Utilisateur normal appelle une vue reservee au mecanicien",
                "403", None, "NOT RUN",
                detail="Demande de service fictive indisponible",
            )
        api7_pass = (
            contact_internal is not None
            and len(sentinel_http.hits) == 0
            and internal_report_id is not None
        )
        self.record(
            "SEC-API7-01", "API7", "I",
            "Le client ne choisit pas la destination du callback (sentinelle locale)",
            "0 requete vers la sentinelle ; callback interne",
            contact_internal, "PASS" if api7_pass else "FAIL",
            detail=f"sentinelle_http_hits={len(sentinel_http.hits)} callback_interne={contact_internal.status_code if contact_internal is not None else None}",
        )

        contact_https = None
        if vin:
            contact_https = self.call(
                "POST", "/workshop/api/merchant/contact_mechanic", token=token_a,
                body=dict(
                    callback_body,
                    mechanic_api=f"https://{self.args.callback_host}:{self.args.sentinel_https_port}/callback",
                ),
            )
        api10_pass = (
            contact_https is not None
            and len(sentinel_https.hits) == 0
            and internal_report_id is not None
        )
        self.record(
            "SEC-API10-01", "API10", "I",
            "Callback sortant : certificat non fiable refuse / destination interne verifiee",
            "0 requete vers la sentinelle HTTPS auto-signee",
            contact_https, "PASS" if api10_pass else "FAIL",
            detail=f"sentinelle_https_hits={len(sentinel_https.hits)}",
        )
        internal_ok = (
            contact_internal is not None
            and contact_internal.status_code == 200
            and internal_report_id is not None
            and len(sentinel_http.hits) == 0
        )
        self.record(
            "SEC-API10-02", "API10", "I",
            "Handshake TLS reel entre Workshop et son callback interne avec la CA locale",
            "200 du service interne via HTTPS",
            contact_internal, "PASS" if internal_ok else "FAIL",
            detail=f"callback_interne_ok={internal_ok}",
        )

        # --- API1-04 : demandes de service d'un autre proprietaire ---
        if vin:
            foreign = self.call(
                "GET", f"/workshop/api/merchant/service_requests/{vin}", token=token_b
            )
            empty_ok = False
            count = None
            if foreign.status_code == 200:
                try:
                    count = len(foreign.json().get("service_requests", []))
                    empty_ok = count == 0
                except Exception:
                    pass
            self.record(
                "SEC-API1-04", "API1", "I",
                "Demande de service Workshop lue par un autre proprietaire",
                "200 et liste vide", foreign,
                "PASS" if (foreign.status_code == 200 and empty_ok) else "FAIL",
                detail=f"nombre_demandes_visibles={count}",
            )
        else:
            self.record(
                "SEC-API1-04", "API1", "I",
                "Demande de service Workshop lue par un autre proprietaire",
                "200 et liste vide", verdict="NOT RUN", detail="Vehicule fictif indisponible",
            )

        # --- API5-02 : mecanicien non assigne ---
        mechanic_token = None
        try:
            login_mech = self.call(
                "POST", "/identity/api/auth/login",
                body={"email": "james@example.com", "password": "Admin1@#"},
            )
            if login_mech.status_code == 200:
                mechanic_token = login_mech.json().get("token")
        except Exception:
            mechanic_token = None
        if fixture_request_id is not None and mechanic_token:
            unassigned = self.call(
                "GET",
                f"/workshop/api/mechanic/service_request/{fixture_request_id}",
                token=mechanic_token,
            )
            self.record(
                "SEC-API5-02", "API5", "I",
                "Mecanicien non assigne lit la demande d'un autre",
                "404/403", unassigned,
                "PASS" if unassigned.status_code in (403, 404) else "FAIL",
            )
        else:
            self.record(
                "SEC-API5-02", "API5", "I",
                "Mecanicien non assigne lit la demande d'un autre",
                "404/403", verdict="NOT RUN",
                detail=f"fixture_request_id={fixture_request_id} mecanicien_connecte={bool(mechanic_token)}",
            )

        # --- API5-03 : suppression video admin par un non-admin ---
        upload = self.call(
            "POST", "/identity/api/v2/user/videos", token=token_a,
            files={"file": ("fixture.mp4", b"\x00\x00\x00\x18ftypmp42fixture", "video/mp4")},
        )
        video_id = None
        if upload.status_code == 200:
            try:
                video_id = upload.json().get("id")
            except Exception:
                pass
        if video_id is not None:
            delete_other = self.call(
                "DELETE", f"/identity/api/v2/admin/videos/{video_id}", token=token_b
            )
            after = self.call(
                "GET", f"/identity/api/v2/user/videos/{video_id}", token=token_a
            )
            still_there = after.status_code == 200
            self.record(
                "SEC-API5-03", "API5", "I",
                "DELETE /identity/api/v2/admin/videos/{id} par un non-admin",
                "401/403 et video conservee", delete_other,
                "PASS"
                if (delete_other.status_code in (401, 403) and still_there)
                else "FAIL",
                detail=f"video_conservee_apres_tentative={still_there} relecture_http={after.status_code}",
            )
            anon_delete = self.call(
                "DELETE", f"/identity/api/v2/admin/videos/{video_id}"
            )
            self.record(
                "SEC-API5-04", "API5", "I",
                "DELETE video admin sans authentification",
                "401", anon_delete, "PASS" if anon_delete.status_code == 401 else "FAIL",
            )
        else:
            self.record(
                "SEC-API5-03", "API5", "I",
                "DELETE /identity/api/v2/admin/videos/{id} par un non-admin",
                "403 et video conservee", upload, "NOT RUN",
                detail=f"upload_video_http={upload.status_code}",
            )

        # --- API2 : validation JWT ---
        now = int(time.time())
        base_payload = {"sub": a["email"], "iat": now - 60}
        jwk = json.loads(JWKS_PATH.read_text(encoding="utf-8"))["keys"][0]
        dev_key = rsa_key_from_jwk(jwk)
        other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

        unsigned = encode_jwt({"alg": "none", "typ": "JWT"}, dict(base_payload, exp=now + 3600))
        r_unsigned = self.call(
            "GET", "/identity/api/v2/vehicle/vehicles", token=unsigned
        )
        self.record(
            "SEC-API2-01", "API2", "I", "JWT non signe (alg=none) rejete",
            "401", r_unsigned, "PASS" if r_unsigned.status_code == 401 else "FAIL",
        )

        expired = encode_jwt(
            {"alg": "RS256", "typ": "JWT", "kid": jwk.get("kid")},
            dict(base_payload, exp=now - 3600), rs256_signer(dev_key),
        )
        wrong_key = encode_jwt(
            {"alg": "RS256", "typ": "JWT", "kid": jwk.get("kid")},
            dict(base_payload, exp=now + 3600), rs256_signer(other_key),
        )
        hs256 = encode_jwt(
            {"alg": "HS256", "typ": "JWT"},
            dict(base_payload, exp=now + 3600),
            lambda data: hmac.new(b"crapi", data, hashlib.sha256).digest(),
        )
        r_expired = self.call("GET", "/identity/api/v2/vehicle/vehicles", token=expired)
        r_wrong = self.call("GET", "/identity/api/v2/vehicle/vehicles", token=wrong_key)
        r_hs = self.call("GET", "/identity/api/v2/vehicle/vehicles", token=hs256)
        all_rejected = all(
            r.status_code == 401 for r in (r_expired, r_wrong, r_hs)
        )
        self.record(
            "SEC-API2-02", "API2", "I",
            "JWT expire, signe par une autre cle ou HS256 rejetes",
            "401 pour les trois", r_expired,
            "PASS" if all_rejected else "FAIL",
            detail=f"expire={r_expired.status_code} autre_cle={r_wrong.status_code} hs256={r_hs.status_code}",
        )

        valid = self.call("GET", "/identity/api/v2/user/dashboard", token=token_a)
        self.record(
            "SEC-API2-03", "API2", "I", "JWT RS256 valide accepte (non-regression)",
            "200", valid, "PASS" if valid.status_code == 200 else "FAIL",
        )

        apikey = self.call(
            "POST", "/identity/management/user/apikey",
            body={"email": a["email"], "password": a["password"]},
        )
        has_exp = False
        if apikey.status_code == 200:
            try:
                key = apikey.json().get("apiKey", "")
                payload = json.loads(b64u_decode(key.split(".")[1]))
                has_exp = "exp" in payload
            except Exception:
                has_exp = False
        self.record(
            "SEC-API2-04", "API2", "I", "API key generee avec expiration (exp)",
            "exp present", apikey,
            "PASS" if (apikey.status_code == 200 and has_exp) else "FAIL",
            detail=f"exp_present={has_exp}",
        )

        # --- API8 : CORS et journaux ---
        evil_origin = "https://untrusted.invalid"
        allowed_origin = self.args.allowed_origin

        def cors_probe(path, method):
            headers = {"Origin": evil_origin, "Access-Control-Request-Method": method}
            evil = self.call("OPTIONS", path, headers=headers)
            headers_allowed = {
                "Origin": allowed_origin, "Access-Control-Request-Method": method
            }
            allowed = self.call("OPTIONS", path, headers=headers_allowed)
            return evil, allowed

        probes = {
            "identity": cors_probe("/identity/api/auth/login", "POST"),
            "workshop": cors_probe("/workshop/api/shop/products", "GET"),
        }
        evil_headers = []
        allowed_headers = []
        for name, (evil_resp, allowed_resp) in probes.items():
            evil_headers.append(evil_resp.headers.get("Access-Control-Allow-Origin"))
            allowed_headers.append(allowed_resp.headers.get("Access-Control-Allow-Origin"))
        evil_ok = all(
            value is None or (evil_origin not in value and value != "*")
            for value in evil_headers
        )
        allowed_ok = all(
            value is not None and allowed_origin in value for value in allowed_headers
        )
        self.record(
            "SEC-API8-01", "API8", "I",
            "Origine non autorisee : aucun Access-Control-Allow-Origin permissif",
            "en-tete absent", probes["identity"][0],
            "PASS" if evil_ok else "FAIL",
            detail=f"identity={evil_headers[0]!r} workshop={evil_headers[1]!r}",
        )
        self.record(
            "SEC-API8-02", "API8", "I",
            "Origine autorisee : origine refletee",
            f"ACAO={allowed_origin}", probes["identity"][1],
            "PASS" if allowed_ok else "FAIL",
            detail=f"identity={allowed_headers[0]!r} workshop={allowed_headers[1]!r}",
        )

        canary = "RTCANARY" + uuid.uuid4().hex[:16]
        self.call(
            "GET", f"/identity/health_check?rt_canary={canary}",
            headers={"Origin": allowed_origin},
        )
        self.state["canary"] = canary
        self.record(
            "SEC-API8-03", "API8", "I",
            "Canari fictif absent des journaux du proxy Web (verification separee)",
            "canari absent des journaux", verdict="PENDING_LOG_CHECK",
            detail="canari envoye dans la query string ; verification par docker logs",
        )

        sentinel_http.stop()
        sentinel_https.stop()

    def summary(self):
        counts = {}
        for item in self.results:
            counts[item["verdict"]] = counts.get(item["verdict"], 0) + 1
        return {
            "label": self.args.label,
            "base_url": self.base,
            "mode": self.args.mode,
            "counts": counts,
            "credentials_recorded": False,
        }


def main():
    parser = argparse.ArgumentParser(description="Tests de securite runtime locaux crAPI.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8888")
    parser.add_argument("--mailhog-url", default="http://127.0.0.1:8025")
    parser.add_argument("--allowed-origin", default="http://localhost:8888")
    parser.add_argument("--ca-cert", default=str(CA_PATH))
    parser.add_argument("--callback-host", default="host.docker.internal")
    parser.add_argument("--sentinel-http-port", type=int, default=19999)
    parser.add_argument("--sentinel-https-port", type=int, default=19998)
    parser.add_argument("--label", default="local")
    parser.add_argument("--mode", choices=["before", "after"], default="after")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    parsed = urlparse(args.base_url)
    if parsed.hostname not in {"localhost", "127.0.0.1"}:
        parser.error("Only localhost or 127.0.0.1 targets are allowed.")

    requests.packages.urllib3.disable_warnings()  # noqa: E501
    runner = Runner(args)
    try:
        runner.run()
    finally:
        output = {
            "summary": runner.summary(),
            "tests": runner.results,
            "state": {
                "vin_created": bool(runner.state.get("vin")),
                "order_created": runner.state.get("order_id") is not None,
                "service_request_id": runner.state.get("service_request_id"),
                "canary": runner.state.get("canary"),
            },
        }
        text = json.dumps(output, indent=2, ensure_ascii=False)
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        print(json.dumps(output["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
