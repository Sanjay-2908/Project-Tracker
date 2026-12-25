"""A minimal stand-in for the company identity provider, for tests only."""
import base64
import hashlib
import json
import secrets
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

PORT = int(sys.argv[1])
ISSUER = f"http://127.0.0.1:{PORT}"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
CODES: dict = {}
PERSON = {"sub": "sso-1", "email": "meera@example.com", "name": "Meera SSO"}


class Handler(BaseHTTPRequestHandler):
    def reply(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/.well-known/openid-configuration":
            self.reply({"issuer": ISSUER, "authorization_endpoint": f"{ISSUER}/authorize",
                        "token_endpoint": f"{ISSUER}/token", "jwks_uri": f"{ISSUER}/jwks",
                        "userinfo_endpoint": f"{ISSUER}/userinfo", "response_types_supported": ["code"],
                        "subject_types_supported": ["public"], "code_challenge_methods_supported": ["S256"],
                        "id_token_signing_alg_values_supported": ["RS256"]})
        elif url.path == "/jwks":
            key = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key()))
            self.reply({"keys": [{**key, "kid": "test", "use": "sig", "alg": "RS256"}]})
        elif url.path == "/authorize":
            code = secrets.token_urlsafe(16)
            CODES[code] = query
            back = {"code": code, **({"state": query["state"]} if "state" in query else {})}
            self.send_response(302)
            self.send_header("Location", f"{query['redirect_uri']}?{urlencode(back)}")
            self.end_headers()
        elif url.path == "/userinfo":
            self.reply(PERSON)
        else:
            self.send_error(404)

    def do_POST(self):
        form = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode()).items()}
        asked = CODES.pop(form.get("code"), None)
        proof = base64.urlsafe_b64encode(hashlib.sha256(form.get("code_verifier", "").encode()).digest())
        if not asked or proof.rstrip(b"=").decode() != asked.get("code_challenge"):
            return self.send_error(400)
        now = int(time.time())
        claims = {**PERSON, "iss": ISSUER, "aud": asked["client_id"], "iat": now, "exp": now + 300}
        if "nonce" in asked:
            claims["nonce"] = asked["nonce"]
        self.reply({"access_token": secrets.token_urlsafe(16), "token_type": "Bearer", "expires_in": 300,
                    "id_token": jwt.encode(claims, KEY, algorithm="RS256", headers={"kid": "test"})})


ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
