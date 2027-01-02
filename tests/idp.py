"""A provider of the company account for the tests: honest by itself, and a test can make it cheat."""
import base64, hashlib, http.server, json, secrets, threading, time, urllib.parse
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa, utils; from cryptography.hazmat.primitives import hashes
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode(); num = lambda n, size=None: b64(n.to_bytes(size or (n.bit_length() + 7) // 8, "big"))
H = {"256": hashes.SHA256(), "384": hashes.SHA384(), "512": hashes.SHA512()}
class Rsa:
    def __init__(s, kid, bits=2048): s.k = rsa.generate_private_key(65537, bits); s.kid = kid; n = s.k.public_key().public_numbers(); s.jwk = {"kty": "RSA", "use": "sig", "kid": kid, "n": num(n.n), "e": num(n.e)}   # no alg, like Entra
    def sign(s, d, alg): return s.k.sign(d, padding.PKCS1v15(), H[alg[2:]])
class Ec:
    def __init__(s, kid): s.k = ec.generate_private_key(ec.SECP256R1()); s.kid = kid; n = s.k.public_key().public_numbers(); s.jwk = {"kty": "EC", "crv": "P-256", "alg": "ES256", "kid": kid, "x": num(n.x, 32), "y": num(n.y, 32)}
    def sign(s, d, alg): r, t = utils.decode_dss_signature(s.k.sign(d, ec.ECDSA(H["256"]))); return r.to_bytes(32, "big") + t.to_bytes(32, "big")
def jwt(key, claims, alg, **head):
    d = b64(json.dumps({"alg": alg, "typ": "JWT", "kid": key.kid, **head}).encode()) + "." + b64(json.dumps(claims).encode()); return d + "." + b64(key.sign(d.encode(), alg))
SECRET = "s3cret:with/odd signs+é"; CLIENT = "ki client"
class IdP:
    """Honest by itself; a test sets `claims`, `forge`, `meta` or `token_status` to make it cheat."""
    def __init__(s):
        s.key = Rsa("k1"); s.alg = "RS256"; s.keys = [s.key]; s.reset(); idp = s
        class W(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def out(self, code, doc, loc=None):
                d = json.dumps(doc).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(d))); loc and self.send_header("Location", loc); self.end_headers(); self.wfile.write(d)
            def do_GET(self):
                p, _, q = self.path.partition("?"); idp.seen.append(p); time.sleep(idp.slow)
                if p.endswith("/.well-known/openid-configuration"): self.out(200, {"issuer": idp.base, "authorization_endpoint": idp.base + "/authorize", "token_endpoint": idp.base + "/token", "jwks_uri": idp.base + "/jwks", "claims_supported": ["sub"], **idp.meta})
                elif p == "/jwks": self.out(200, {"keys": [{"kty": "oct", "k": "AAAA", "kid": "k1"}, {"kty": "RSA", "use": "enc", "kid": "k1", "n": "AQAB", "e": "AQAB"}] + [k.jwk for k in idp.keys]})
                elif p == "/authorize":
                    a = dict(urllib.parse.parse_qsl(q)); idp.asked = a; c = secrets.token_urlsafe(12) + "+/="; idp.codes[c] = a; self.out(302, {}, a["redirect_uri"] + "?" + urllib.parse.urlencode({"code": c, "state": a["state"], **idp.extra}))
                else: self.out(404, {})
            def do_POST(self):
                f = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode())); idp.seen.append("/token"); a = idp.codes.pop(f.get("code"), None); basic = base64.b64decode(self.headers.get("Authorization", "Basic ")[6:]).decode()
                who = basic == urllib.parse.quote_plus(CLIENT) + ":" + urllib.parse.quote_plus(SECRET) if idp.way == "basic" else not basic and f.get("client_id") == CLIENT and f.get("client_secret") == SECRET
                good = a and who and f.get("grant_type") == "authorization_code" and f.get("redirect_uri") == a["redirect_uri"] and a["code_challenge_method"] == "S256" and b64(hashlib.sha256(f.get("code_verifier", "").encode()).digest()) == a["code_challenge"]
                if not good or idp.token_status != 200: return self.out(idp.token_status if good else 400, {"error": "invalid_grant"})
                now = int(time.time()); c = {"iss": idp.base, "aud": CLIENT, "sub": "u1", "email": "Anna@Firm.lv", "email_verified": True, "groups": ["Staff"], "nonce": a["nonce"], "iat": now, "exp": now + 300, **idp.claims}; c = {k: v for k, v in c.items() if v is not None}
                idp.token = idp.forge(c) if idp.forge else jwt(idp.key, c, idp.alg); self.out(200, {"id_token": idp.token, "access_token": "at-" + secrets.token_hex(8), "token_type": "Bearer", "expires_in": 300})
        s.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), W); s.base = f"http://127.0.0.1:{s.srv.server_address[1]}"; s.up()
    def reset(s): s.claims = {}; s.forge = None; s.meta = {}; s.extra = {}; s.token_status = 200; s.slow = 0; s.way = "basic"; s.seen = getattr(s, "seen", []); s.codes = {}
    def up(s): threading.Thread(target=s.srv.serve_forever, daemon=True).start()
