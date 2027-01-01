"""Single sign-on, against a provider of this test that can also cheat. `test_sso.py kib` or `test_sso.py panel`: both
programs share office/sso.blood. Each starts on a port and in a folder of its own; no index and no real account is needed."""
import base64, hashlib, hmac, http.client, http.server, json, os, pathlib, re, secrets, shutil, socket, subprocess, sys, tempfile, threading, time, urllib.parse
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa, utils; from cryptography.hazmat.primitives import hashes, serialization
WHAT = sys.argv[1]; ROOT = pathlib.Path(__file__).resolve().parent.parent; PANEL = pathlib.Path(os.environ.get("PANEL_REPO", ROOT.parent / "blood-lab"))
PRE, HOME, PORT = {"kib": ("KI", "/admin", 8931), "panel": ("PANEL", "/panel", 8951)}[WHAT]
bad = []
def check(name, cond, note=""): print(("ok   " if cond else "FAIL ") + name, str(note)[:400] if not cond else "", flush=True); bad.append(name) if not cond else None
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
def req(method, url, form=None, cookie="", **head):
    u = urllib.parse.urlsplit(url); c = http.client.HTTPConnection(u.hostname, u.port, timeout=30); h = {"Cookie": cookie, **head}
    if form is not None: h["Content-Type"] = "application/x-www-form-urlencoded"
    c.request(method, u.path + ("?" + u.query if u.query else ""), urllib.parse.urlencode(form) if form is not None else None, h); r = c.getresponse(); return r.status, r.getheaders(), r.read().decode()
ME = f"http://localhost:{PORT}"; head = lambda h, n: next((v for k, v in h if k.lower() == n.lower()), "")
def begin(): s, h, b = req("GET", ME + HOME + "/sso"); return s, head(h, "Location"), head(h, "Set-Cookie")
def at_provider(loc): return head(req("GET", loc)[1], "Location")
def finish(back, cookie): s, h, b = req("GET", back, cookie=cookie.split(";")[0]); return s, next((v.split(";")[0] for k, v in h if k.lower() == "set-cookie" and v.startswith("office=")), ""), b
def whole(): s, loc, c = begin(); return finish(at_provider(loc), c) if s == 303 and loc.startswith("http") else (s, "", "")
def inside(c): s, h, b = req("GET", ME + HOME, cookie=c); return s == 200 and "Sign out" in b, b
T = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get("TMPDIR", "/tmp"))); S = T / "state"; S.mkdir(mode=0o700); logs = []; idp = IdP(); p = None
if WHAT == "panel": D = T / "out"; D.mkdir(); subprocess.run(["npx", "tsx", PANEL / "panel/tests/node_side.mts", "make", D], cwd=os.environ.get("STEM_CELL", ROOT.parent / "stem-cell"), check=True, capture_output=True); EXE = PANEL / "out-panel"; KEY = [EXE, "key", "boss", S]; RUN = [EXE, D, S]; env = {"PANEL_PORT": str(PORT)}
else: EXE = ROOT / os.environ.get("KIB", "out-kib"); KEY = [EXE, "admin-key", "boss"]; RUN = [EXE]; env = {"KI_STATE": str(S), "KI_DB_URL": "postgres://x:x@127.0.0.1:1/x?sslmode=disable", "KI_EMBED_URL": "http://127.0.0.1:1/v1", "KI_ACCESS": str(ROOT / ".local/access.json"), "KI_PORT": str(PORT)}
clean = {k: v for k, v in os.environ.items() if not k.startswith(("KI_", "PANEL_"))}
SSO = lambda **o: {f"{PRE}_{k}": v for k, v in {"PUBLIC_URL": ME, "SSO_ISSUER": idp.base, "SSO_CLIENT_ID": CLIENT, "SSO_CLIENT_SECRET": SECRET, "SSO_LABEL": "Firm <b>ID</b>", "SSO_EMAIL_DOMAINS": "firm.lv", "SSO_ADMINS": "anna@firm.lv, group:KI admins", **o}.items() if v is not None}
def start(e):
    global p, now_env
    now_env = e
    if p: p.terminate(); p.wait(15)
    log = open(T / f"log{len(logs)}", "w"); logs.append(T / f"log{len(logs)}"); p = subprocess.Popen([*map(str, RUN)], env={**clean, **env, **e}, stderr=log, stdout=log)
    for _ in range(100):
        try: socket.create_connection(("127.0.0.1", PORT), .2).close(); return
        except OSError: time.sleep(.05)
    raise SystemExit("did not start: " + logs[-1].read_text())
last = lambda: [json.loads(x) for f in sorted(S.glob("20*.jsonl")) for x in f.read_text().splitlines() if x.strip()][-1]
now_env = {}; count = 0
def refused(name, why, code=403):
    """The journal takes 20 refusals a minute (a stranger must not fill it), so the server is started anew before that."""
    global count
    count += 1
    if count % 12 == 1: start(now_env)
    s, c, b = whole(); l = last(); check("refused: " + name, s == code and not c and "Go on" not in b and not l["ok"] and why in l["note"], (s, c, l["note"])); idp.reset()
try:
    BOSS = subprocess.run([*map(str, KEY)], env={**clean, **env}, capture_output=True, text=True).stdout.strip(); assert len(BOSS) == 64
    local = lambda: req("POST", ME + HOME + "/login", {"key": BOSS})[0]; page = lambda: req("GET", ME + HOME + "/login")[2]
    # off by default
    start({}); b = page(); check("nothing set: a key only", "Sign in with" not in b and 'name="key"' in b and local() == 303); s, loc, c = begin(); check("and no way to a provider", loc == HOME + "/login" and req("GET", ME + HOME + "/sso/callback?code=x&state=y")[0] == 403)
    # on
    start(SSO()); b = page(); check("both doors, the label is text", "Sign in with Firm &lt;b&gt;ID" in b and 'name="key"' in b); check("a key still works", local() == 303); s, loc, c = begin(); q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(loc).query))
    check("the way there", s == 303 and loc.startswith(idp.base + "/authorize?") and q["code_challenge_method"] == "S256" and q["redirect_uri"] == f"{ME}{HOME}/sso/callback" and q["client_id"] == CLIENT and len({q["state"], q["nonce"], q["code_challenge"]}) == 3 and SECRET not in loc, loc)
    check("its cookie", all(x in c for x in ("HttpOnly", "SameSite=Lax", f"Path={HOME}/sso", "Max-Age=600")) and q["state"] not in c, c)
    back = at_provider(loc); s, C, b = finish(back, c); ok, b2 = inside(C); check("Anna is in", s == 200 and ok and "anna@firm.lv" in b2, (s, b[:200])); l = last(); check("the journal says how", l["who"] == "anna@firm.lv" and l["act"] == "login" and l["ok"] and "company account" in l["note"], l)
    s, x, b = finish(back, c); check("the same answer again opens nothing", s == 403 and not x)
    w = re.search(r'name="form" value="(\w+)"', b2)[1]; s, h, b = req("POST", ME + HOME + "/keys", {"form": w, "name": "boss2" if WHAT == "panel" else "agent", "project": "joined", "until": ""}, C); check("and may do what an admin does", "<pre>" in b or "did not answer" in b, b[-600:])
    req("POST", ME + HOME + "/logout", {"form": w}, C); check("signed out", not inside(C)[0])
    # this browser only
    s, loc, c = begin(); back = at_provider(loc); check("without the cookie", finish(back, "")[0] == 403); s2, loc2, c2 = begin(); check("with the cookie of another sign-in", finish(back, c2)[0] == 403)
    check("another state", finish(re.sub(r"state=\w+", "state=" + "0" * 64, back), c)[0] == 403); n = len(idp.seen); finish(f"{ME}{HOME}/sso/callback?error=access_denied&error_description=<b>x</b>&state=zz", ""); check("a stranger's address asks the provider nothing", len(idp.seen) == n)
    part = lambda seed, what: hashlib.sha256(f"office sso {what} {seed}".encode()).hexdigest()
    for name, t in (("from 11 minutes ago", -660), ("from tomorrow", 86400), ):
        seed = f"{int(time.time()) + t}-" + "a" * 64; check("a cookie " + name, finish(f"{ME}{HOME}/sso/callback?code=x&state={part(seed, 'state')}", "office_sso=" + seed)[0] == 403)
    for seed in ("", "-", "x-" + "a" * 64, "9" * 90 + "-"): check("an odd cookie", finish(f"{ME}{HOME}/sso/callback?code=x&state={part(seed, 'state')}", "office_sso=" + seed)[0] == 403)
    s, loc, c = begin(); st = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(loc).query))["state"]; s, x, b = finish(f"{ME}{HOME}/sso/callback?error=access_denied&error_description=evil%3Cb%3E&state={st}", c); check("the person said no there", s == 403 and "evil" not in b and "did not let you through" in b and "evil" not in json.dumps(last()))
    # a token that is not right
    now = int(time.time()); other = Rsa("k1"); weak = Rsa("weak", 1024); pem = idp.key.k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    def hs(c): d = b64(b'{"alg":"HS256","typ":"JWT","kid":"k1"}') + "." + b64(json.dumps(c).encode()); return d + "." + b64(hmac.new(pem, d.encode(), "sha256").digest())
    def swapped(c): t = jwt(idp.key, c, "RS256").split("."); return ".".join([t[0], b64(json.dumps({**c, "email": "anna@firm.lv", "x": 1}).encode()), t[2]])
    for name, forge, why in (("signed by another key", lambda c: jwt(other, c, "RS256"), "signature"), ("changed on the way", swapped, "signature"), ("no signature", lambda c: b64(b'{"alg":"none"}') + "." + b64(json.dumps(c).encode()) + ".", ""), ("alg none with some bytes", lambda c: b64(b'{"alg":"none","kid":"k1"}') + "." + b64(json.dumps(c).encode()) + ".AAAA", "not accepted"), ("HMAC with the public key", hs, "not accepted"), ("a critical header", lambda c: jwt(idp.key, c, "RS256", crit=["b64"], b64=False), "cannot be read"), ("not a token", lambda c: "hello", "cannot be read"), ("a cut signature", lambda c: jwt(idp.key, c, "RS256")[:-40], "")): idp.forge = forge; refused(name, why)
    for name, cl, why in (("out of date", {"exp": now - 120}, "out of date"), ("no end", {"exp": None}, ""), ("from the future", {"iat": now + 3600, "exp": now + 7200}, "future"), ("for another application", {"aud": "other"}, "another application"), ("for many, and another asked", {"aud": [CLIENT, "other"], "azp": "other"}, "another application"), ("for many, nobody named", {"aud": [CLIENT, "other"]}, "another application"), ("another azp", {"azp": "other"}, "another application"), ("another issuer", {"iss": "https://evil.example"}, "another provider"), ("another nonce", {"nonce": "x"}, "another sign-in"), ("no nonce", {"nonce": None}, "another sign-in"), ("no subject", {"sub": None}, ""),
        ("mail not confirmed", {"email_verified": False}, "not confirmed"), ("mail not confirmed, as a word", {"email_verified": "false"}, "not confirmed"), ("nothing said about the mail", {"email_verified": None}, "not confirmed"), ("no mail", {"email": None}, "no mail"), ("another domain", {"email": "anna@evil.lv"}, "another domain"), ("a domain that only ends so", {"email": "anna@notfirm.lv"}, "another domain"), ("two at signs", {"email": "anna@firm.lv@evil.lv"}, "another domain"), ("a stranger of the firm", {"email": "peter@firm.lv"}, "not on the list"), ("a mail that looks like a group", {"email": "group:ki admins@firm.lv"}, "not on the list"), ("groups that are not a list", {"email": "peter@firm.lv", "groups": {"ki admins": 1}}, "not on the list")): idp.claims = cl; refused(name, why)
    idp.extra = {"iss": "https://evil.example"}; refused("the answer names another provider", "another provider"); idp.token_status = 500; refused("the provider fails at the token", "answered 500")
    idp.claims = {"aud": [CLIENT, "x"], "azp": CLIENT, "email_verified": "true"}; check("let in: for many, and we asked", whole()[0] == 200); idp.claims = {"email": "peter@firm.lv", "groups": ["Staff", "KI Admins"]}; s, C, b = whole(); check("let in: by a group", s == 200 and inside(C)[0]); idp.reset()
    for a in ("RS384", "RS512"): idp.alg = a; check("signed with " + a, whole()[0] == 200)
    idp.alg = "RS256"; idp.extra = {"iss": idp.base}; check("the answer names this provider", whole()[0] == 200); idp.reset()
    # the provider takes a new key: an honest token must go through without a restart (a key set is asked again after half a minute)
    k2 = Ec("k2"); k = idp.key; idp.key, idp.alg, idp.keys = k, "RS256", [k]; start(SSO()); t = time.time(); whole(); idp.key, idp.alg, idp.keys = k2, "ES256", [k, k2]; refused("a new key in the first half minute", "does not name"); time.sleep(max(0, 31 - time.time() + t)); s, C, b = whole(); check("a new key after that, without a restart", s == 200 and inside(C)[0], last())
    idp.way = "post"; idp.meta = {"token_endpoint_auth_methods_supported": ["client_secret_post"]}; start(SSO()); s, C, b = whole(); check("ES256, and the secret in the form", s == 200 and inside(C)[0], last()); idp.forge = lambda c: jwt(Ec("k2"), c, "ES256"); s, x, b = whole(); check("refused: ES256 by another key", s == 403 and "signature" in last()["note"]); idp.reset(); idp.keys.append(weak); idp.key, idp.alg = weak, "RS256"
    start(SSO()); refused("a weak key of 1024 bits", "signature"); idp.keys = [k]; idp.key = k
    # the provider about itself
    for name, m, why in (("calls itself otherwise", {"issuer": "https://x.example"}, ""), ("keys over plain http", {"jwks_uri": "http://192.168.0.1/jwks"}, ""), ("token address elsewhere in plain", {"token_endpoint": "http://example.com/t"}, "")): idp.meta = m; start(SSO()); s, loc, c = begin(); check("refused: the provider " + name, s == 503 and not loc and local() == 303, (s, loc)); idp.reset()
    start(SSO()); idp.srv.shutdown(); idp.srv.server_close(); t = time.time(); s, loc, c = begin(); check("the provider is down: a page, and the key works", s == 503 and time.time() - t < 6 and local() == 303); t = time.time(); [begin() for _ in range(20)]; check("and it is not asked each time", time.time() - t < 1, time.time() - t)
    port = idp.srv.server_address[1]; idp.srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), idp.srv.RequestHandlerClass); idp.up()
    # Entra: nothing about the mail
    start(SSO(SSO_TRUST_EMAIL="on")); idp.claims = {"email_verified": None}; check("TRUST_EMAIL: nothing said is enough", whole()[0] == 200); idp.claims = {"email_verified": False}; refused("and said to be untrue is not", "not confirmed")
    # the secret from a file, groups deeper in the token
    (T / "secret").write_text(SECRET + "\n"); start(SSO(SSO_CLIENT_SECRET=None, SSO_CLIENT_SECRET_FILE=str(T / "secret"), SSO_GROUPS_CLAIM="realm.roles")); idp.claims = {"email": "peter@firm.lv", "realm": {"roles": ["ki admins"]}}; check("the secret from a file, groups like Keycloak's", whole()[0] == 200); idp.reset()
    # looks only
    start(SSO(SSO_ADMINS="boss@firm.lv", SSO_VIEWERS="*")); s, C, b = whole()
    if WHAT == "panel": w = re.search(r'name="form" value="(\w+)"', inside(C)[1])[1]; check("a viewer looks and changes nothing", s == 200 and req("POST", ME + "/panel/drop", {"form": w, "seq": 3}, C)[0] == 403 and "SECRET" not in req("GET", ME + "/panel/message?seq=3", cookie=C)[2] and req("GET", ME + "/panel/keys", cookie=C)[0] == 403)
    else: check("no admin right, no admin pages", s == 403 and not C and "no admin right" in last()["note"])
    # the switches
    start(SSO(LOCAL_LOGIN="off")); b = page(); check("keys off: only the company account", "Sign in with Firm" in b and 'name="key"' not in b and local() == 403 and whole()[0] == 200)
    start(SSO(SSO="off")); b = page(); check("single sign-on off: only the key", "Sign in with" not in b and local() == 303 and begin()[1] == HOME + "/login")
    start(SSO(SSO="off", LOCAL_LOGIN="off")); b = page(); check("both off: nobody", "switched off" in b and local() == 403 and begin()[1] == HOME + "/login" and not inside("")[0])
    for name, e, why in (("a private http address", {"PUBLIC_URL": "http://192.168.0.5:8901"}, "PUBLIC_URL"), ("no client", {"SSO_CLIENT_ID": None}, "CLIENT_ID"), ("nobody named", {"SSO_ADMINS": None}, "ADMINS"), ("everybody of the whole world", {"SSO_ADMINS": "*", "SSO_EMAIL_DOMAINS": None}, "EMAIL_DOMAINS"), ("a secret file that is not there", {"SSO_CLIENT_SECRET_FILE": "/nosuch"}, "SECRET_FILE"), ("a wrong word", {"SSO": "offf"}, "on or off"), ("an issuer in plain http", {"SSO_ISSUER": "http://login.example"}, "ISSUER")):
        start(SSO(**e)); time.sleep(.1); check("wrong setting: " + name, "Sign in with" not in page() and local() == 303 and why in logs[-1].read_text(), logs[-1].read_text())
    start(SSO(LOCAL_LOGIN="offf")); check("a wrong word for keys shuts that door", local() == 403 and whole()[0] == 200)
    # a real browser: the session cookie is strict, and the person comes from another site
    start(SSO()); js = T / "b.mjs"; js.write_text(f"""import {{ createRequire }} from 'module'; const r = createRequire(process.env.PW); const {{ chromium }} = r('playwright-core');
const b = await chromium.launch({{ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] }}); const p = await b.newPage(); const bad = []; p.on('console', m => m.type() == 'error' && bad.push(m.text()));
await p.goto('{ME}{HOME}'); if (process.env.SHOT) await p.screenshot({{ path: process.env.SHOT + '/login-{WHAT}.png' }}); await p.click('a.main'); await p.waitForURL('{ME}{HOME}', {{ timeout: 15000 }}); const t = await p.textContent('header'); await p.click('nav a:nth-child(2)'); console.log(JSON.stringify({{ t, second: await p.textContent('h1'), bad }})); await b.close();""")
    r = subprocess.run(["node", js], capture_output=True, text=True, env={**os.environ, "PW": os.environ.get("PW", "")}, timeout=60); d = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}; check("Chrome: one click, and in", "anna@firm.lv" in d.get("t", "") and "ign in" not in d.get("second", "ign in") and not d["bad"], r.stdout[-300:] + r.stderr[-600:])
    everything = "".join(f.read_text() for f in [*logs, *S.glob("*.jsonl")]); check("no secret, token or key in the logs and the journal", not any(x in everything for x in (SECRET, urllib.parse.quote_plus(SECRET), BOSS, idp.token, idp.token.split(".")[2])))
finally:
    if p: p.terminate(); p.wait(15)
    shutil.rmtree(T)
print("FAILED:", bad) if bad else print("all passed"); sys.exit(bool(bad))
