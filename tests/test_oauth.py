"""Sign-in of an agent through the browser, and rights from the groups of the company account. A server of its own on a port and
in a folder of its own. With KI_DB_URL and KI_EMBED_URL of an index it also asks the index what each one sees."""
import base64, hashlib, html, http.client, json, os, pathlib, re, secrets, socket, subprocess, sys, tempfile, time, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from idp import IdP, CLIENT, SECRET, b64
ROOT = pathlib.Path(__file__).resolve().parent.parent; EXE = ROOT / os.environ.get("KIB", "out-kib"); PORT = 8935; ME = f"http://localhost:{PORT}"; DB = "KI_DB_URL" in os.environ
bad = []
def check(name, cond, note=""): print(("ok   " if cond else "FAIL ") + name, str(note)[:500] if not cond else "", flush=True); bad.append(name) if not cond else None
def req(method, url, body=None, cookie="", **head):
    u = urllib.parse.urlsplit(url); c = http.client.HTTPConnection(u.hostname, u.port, timeout=40); h = {"Cookie": cookie, **{k.replace("_", "-"): v for k, v in head.items()}}
    if isinstance(body, dict): h.setdefault("Content-Type", "application/x-www-form-urlencoded"); body = urllib.parse.urlencode(body)
    c.request(method, u.path + ("?" + u.query if u.query else ""), body, h); r = c.getresponse(); return r.status, r.getheaders(), r.read().decode()
head = lambda h, n: next((v for k, v in h if k.lower() == n.lower()), ""); J = json.loads
T = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get("TMPDIR", "/tmp"))); S = T / "state"; S.mkdir(mode=0o700); logs = []; idp = IdP(); p = None
clean = {k: v for k, v in os.environ.items() if not k.startswith("KI_")}
KEYS = {n: secrets.token_hex(32) for n in ("owner", "dev", "nosrc")}; sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
(T / "access.json").write_text(json.dumps({"tokens": [{"name": "owner", "sha256": sha(KEYS["owner"]), "projects": ["*"], "admin": True}, {"name": "dev", "sha256": sha(KEYS["dev"]), "projects": ["joined"]}, {"name": "nosrc", "sha256": sha(KEYS["nosrc"]), "projects": ["joined"], "source": False}]}))
env = {"KI_STATE": str(S), "KI_DB_URL": os.environ.get("KI_DB_URL", "postgres://x:x@127.0.0.1:1/x?sslmode=disable"), "KI_EMBED_URL": os.environ.get("KI_EMBED_URL", "http://127.0.0.1:1/v1"), "KI_ACCESS": str(T / "access.json"), "KI_PORT": str(PORT), "KI_DESKS": "1", "KI_WORKERS": "2"}
MAP = "ki-admins=*:admin; staff=joined; contractors=crews:no-source"
BASE = {"KI_PUBLIC_URL": ME, "KI_SSO_ISSUER": idp.base, "KI_SSO_CLIENT_ID": CLIENT, "KI_SSO_CLIENT_SECRET": SECRET, "KI_SSO_LABEL": "Firm", "KI_SSO_EMAIL_DOMAINS": "firm.lv", "KI_SSO_GROUPS": MAP}
def start(**more):
    global p
    stop(); e = {**clean, **env, **{k: v for k, v in {**BASE, **more}.items() if v is not None}}
    log = open(T / f"log{len(logs)}", "w"); logs.append(T / f"log{len(logs)}"); p = subprocess.Popen([EXE], env=e, stderr=log, stdout=log)
    for _ in range(200):
        try:
            for q in (PORT, PORT + 1): socket.create_connection(("127.0.0.1", q), .2).close()
            return
        except OSError: time.sleep(.05)
    raise SystemExit("did not start: " + logs[-1].read_text())
def stop():
    if p and p.poll() is None: p.terminate(); p.wait(15)
journal = lambda: [J(x) for f in sorted(S.glob("20*.jsonl")) for x in f.read_text().splitlines() if x.strip()]
seats = lambda: J((S / "signins.json").read_text())["all"]
BACK = "http://localhost:45454/callback"
def register(uris=(BACK,), name="Test <b>Agent</b>"): return req("POST", ME + "/register", json.dumps({"client_name": name, "redirect_uris": list(uris)}), Content_Type="application/json")
CID = None
def wish(**o):
    v = secrets.token_urlsafe(48); q = {"response_type": "code", "client_id": CID, "redirect_uri": BACK, "state": secrets.token_hex(8), "code_challenge": b64(hashlib.sha256(v.encode()).digest()), "code_challenge_method": "S256", "resource": ME + "/mcp", **o}
    return v, {k: x for k, x in q.items() if x is not None}
ask = lambda q: req("GET", ME + "/authorize?" + urllib.parse.urlencode(q)); hidden = lambda b, n: html.unescape(re.search(f'name="{n}" value="([^"]*)"', b)[1])
def target(b): m = re.search(r'http-equiv="refresh" content="0;url=([^"]*)"', b); return html.unescape(m[1]) if m else ""
params = lambda u: dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query))
def with_key(key, **o): v, q = wish(**o); b = ask(q)[2]; s, h, b = req("POST", ME + "/authorize", {"ask": hidden(b, "ask"), "key": key}); return v, q, s, b
def token(**f): s, h, b = req("POST", ME + "/token", {"client_id": CID, **f}); return s, J(b), h
def trade(v, q, to, **o): return token(**{"grant_type": "authorization_code", "code": params(to).get("code", ""), "redirect_uri": q["redirect_uri"], "code_verifier": v, "resource": ME + "/mcp", **o})
def sign_in(key): v, q, s, b = with_key(key); return trade(v, q, target(b))[1]
def account(**claims):
    """The whole way with the company account, up to the page that asks for a yes."""
    idp.claims = claims; v, q = wish(); b = ask(q)[2]; go = html.unescape(re.search(r'href="(/authorize/sso[^"]*)"', b)[1]); s, h, b = req("GET", ME + go); cookies = "; ".join(x.split(";")[0] for k, x in h if k.lower() == "set-cookie")
    back = head(req("GET", head(h, "Location"))[1], "Location"); s, h, b = req("GET", back, cookie=cookies); return v, q, s, b, back, cookies
def allow(v, q, b): s, h, b = req("POST", ME + "/authorize", {"ticket": hidden(b, "ticket")}); return trade(v, q, target(b))
renew = lambda r, **o: token(**{"grant_type": "refresh_token", "refresh_token": r, **o})
def call(tok, tool="version", args=None): s, h, b = req("POST", ME + "/call", json.dumps({"name": tool, "arguments": args or {}}), Authorization="Bearer " + tok, Content_Type="application/json"); return s, b
let_in = lambda tok: call(tok)[0] != 401; sees = lambda tok: (re.search(r" in: ([\w, -]*)", call(tok)[1]) or [0, ""])[1]
MCP = {"Content_Type": "application/json", "Accept": "application/json, text/event-stream"}
try:
    start()
    # where to sign in
    s, h, b = req("POST", ME + "/mcp", "{}", **MCP); w = head(h, "WWW-Authenticate"); check("no token: 401 and where to go", s == 401 and w == f'Bearer resource_metadata="{ME}/.well-known/oauth-protected-resource/mcp"', w)
    s, h, b = req("POST", ME + "/mcp", "{}", Authorization="Bearer nope", **MCP); check("a wrong token: the same and invalid_token", s == 401 and 'error="invalid_token"' in head(h, "WWW-Authenticate"))
    s, h, b = req("GET", ME + "/.well-known/oauth-protected-resource/mcp"); d = J(b); check("the resource says its server", d["resource"] == ME + "/mcp" and d["authorization_servers"] == [ME] and J(req("GET", ME + "/.well-known/oauth-protected-resource")[2]) == d)
    d = J(req("GET", ME + "/.well-known/oauth-authorization-server")[2]); check("the server says its addresses", d["issuer"] == ME and d["code_challenge_methods_supported"] == ["S256"] and d["authorization_response_iss_parameter_supported"] is True and d["registration_endpoint"] == ME + "/register", d)
    # registration
    s, h, b = register(); d = J(b); CID = d["client_id"]; check("a program registers", s == 201 and d["token_endpoint_auth_method"] == "none" and "client_secret" not in d, b)
    for name, u in (("another host", "https://evil.example/cb"), ("http elsewhere", "http://evil.example/cb"), ("a host that only begins so", "http://localhost.evil.example/"), ("a user part", "http://localhost@evil.example/"), ("a backslash", "http://evil.example\\@localhost/"), ("a script", "javascript:alert(1)"), ("an app scheme", "cursor://x/cb")): check("not registered: " + name, register([u])[0] == 400 and register([BACK, u])[0] == 400)
    check("not registered: nothing, too many, no JSON", register([])[0] == 400 and register([BACK] * 11)[0] == 400 and req("POST", ME + "/register", "x")[0] == 400 and req("POST", ME + "/register", "[1]")[0] == 400 and req("POST", ME + "/register", json.dumps({"redirect_uris": [BACK], "client_name": "x" * 9000}))[0] == 400)
    # the page
    v, q = wish(); s, h, b = ask(q); check("the page says who asks and where the answer goes", s == 200 and "Test &lt;b&gt;Agent" in b and "<b>Agent" not in b and "localhost:45454" in b and "Sign in with Firm" in b and 'name="key"' in b, b[-900:]); check("and nobody can frame it", "frame-ancestors 'none'" in head(h, "Content-Security-Policy") and head(h, "Cache-Control") == "no-store")
    evil = "ki-" + b64(json.dumps({"n": "x", "u": ["https://evil.example/"]}).encode())
    for name, o in (("an unknown program", {"client_id": "ki-nope"}), ("a made up program", {"client_id": evil, "redirect_uri": "https://evil.example/"}), ("an address it did not register", {"redirect_uri": "http://localhost:45454/other"}), ("another host", {"redirect_uri": "https://evil.example/callback"}), ("no address", {"redirect_uri": None})): s, h, b = ask(wish(**o)[1]); check("nobody is sent anywhere: " + name, s == 400 and not head(h, "Location"), (s, h))
    for name, o, e in (("no PKCE", {"code_challenge": None}, "invalid_request"), ("plain PKCE", {"code_challenge_method": "plain"}, "invalid_request"), ("another resource", {"resource": "https://other.example/mcp"}, "invalid_target"), ("a token at once", {"response_type": "token"}, "unsupported_response_type")):
        s, h, b = ask(wish(**o)[1]); a = params(head(h, "Location")); check("sent back with an error: " + name, s == 303 and a["error"] == e and a["iss"] == ME and "state" in a, (s, h))
    # with a key
    v, q, s, b = with_key(KEYS["dev"], redirect_uri="http://localhost:50000/callback"); to = target(b); a = params(to); check("the code goes to the port of now, with state and iss", s == 200 and to.startswith("http://localhost:50000/callback?") and a["state"] == q["state"] and a["iss"] == ME and a["code"].startswith("kbc_"), to)
    s, t, h = trade(v, q, to); A, R = t["access_token"], t["refresh_token"]; check("a code gives tokens", s == 200 and t["token_type"] == "Bearer" and t["expires_in"] == 28800 and head(h, "Cache-Control") == "no-store", t); check("the token opens the server", let_in(A)); check("the file has no token in it", A not in (S / "signins.json").read_text() and R not in (S / "signins.json").read_text() and sha(A) in (S / "signins.json").read_text())
    check("the same code again ends the sign-in", trade(v, q, to)[1]["error"] == "invalid_grant" and not let_in(A) and not seats())
    for name, o in (("another verifier", {"code_verifier": "x" * 50}), ("a short verifier", {"code_verifier": "x"}), ("no verifier", {"code_verifier": ""}), ("another address", {"redirect_uri": BACK + "2"}), ("another program", {"client_id": J(register(name="Other")[2])["client_id"]})):
        v, q, s, b = with_key(KEYS["dev"]); to = target(b); s, t, h = trade(v, q, to, **o); check("no tokens: " + name, s == 400 and t["error"] == "invalid_grant" and trade(v, q, to)[0] == 400, t)
    check("no tokens: an unknown program, grant, resource", token(client_id="ki-x", grant_type="refresh_token")[:1] == (401,) and token(grant_type="password")[1]["error"] == "unsupported_grant_type" and renew("x", resource="https://other.example")[1]["error"] == "invalid_target" and renew("kbr_" + "a" * 96)[1]["error"] == "invalid_grant")
    v, q, s, b = with_key("wrong"); check("a wrong key: the page again", s == 401 and not target(b) and "does not open" in b and journal()[-1]["act"] == "signin" and not journal()[-1]["ok"])
    t = sign_in(KEYS["owner"]); v, q, s, b = with_key(t["access_token"]); check("a token is no key for a sign-in", s == 401 and not target(b)); s, h, b = req("POST", ME + "/admin/login", {"key": t["access_token"]}); check("and opens no admin pages", s == 401 and not head(h, "Set-Cookie"))
    # renewal
    t = sign_in(KEYS["dev"]); s, t2, h = renew(t["refresh_token"]); check("a refresh gives a new pair", s == 200 and t2["refresh_token"] != t["refresh_token"] and let_in(t2["access_token"]) and let_in(t["access_token"])); s, t3, h = renew(t["refresh_token"]); check("two sessions at the same moment both go on", s == 200 and let_in(t3["access_token"]) and renew(t2["refresh_token"])[0] == 200)
    f = S / "signins.json"; d = J(f.read_text()); n = len(d["all"])
    for x in d["all"]:
        for y in x["spent"]: y["at"] -= 100
        for y in x["pairs"]: y["until"] -= 100 if not y["refresh"] else 0
    f.write_text(json.dumps(d)); check("a minute later the old access token is out", not let_in(t["access_token"]) and let_in(t3["access_token"])); s, x, h = renew(t["refresh_token"]); check("and the used refresh token ends the whole sign-in", s == 400 and not let_in(t3["access_token"]) and len(seats()) == n - 1 and "twice" in journal()[-1]["note"], x)
    t = sign_in(KEYS["dev"]); other = J(register(name="Other")[2])["client_id"]; check("a refresh token of another program", renew(t["refresh_token"], client_id=other)[0] == 400 and renew(t["refresh_token"])[0] == 200)
    # a restart asks nobody again; the end of the key is the end of the sign-in
    t = sign_in(KEYS["nosrc"]); start(); check("after a restart both tokens work", let_in(t["access_token"]) and renew(t["refresh_token"])[0] == 200)
    def admin():
        s, h, b = req("POST", ME + "/admin/login", {"key": KEYS["owner"]}); c = head(h, "Set-Cookie").split(";")[0]; return c, hidden(req("GET", ME + "/admin/keys", cookie=c)[2], "form")
    c, form = admin(); act = lambda path, **f: req("POST", ME + path, {"form": form, **f}, cookie=c); keys = lambda: req("GET", ME + "/admin/keys", cookie=c)[2]
    b = keys(); check("the page lists the sign-ins", "Agents signed in through the browser" in b and "Test &lt;b&gt;Agent" in b and "nosrc" in b)
    act("/admin/keys/switch", name="nosrc", to="off"); check("the key is switched off: the agent is out", not let_in(t["access_token"])); act("/admin/keys/switch", name="nosrc", to="on")
    t = sign_in(KEYS["nosrc"]); i = next(x["id"] for x in seats() if sha(t["access_token"]) in json.dumps(x)); check("without the word of the form nothing ends", req("POST", ME + "/admin/signins/end", {"id": i}, cookie=c)[0] == 403 and let_in(t["access_token"])); act("/admin/signins/end", id=i); check("End ends it", not let_in(t["access_token"]) and renew(t["refresh_token"])[0] == 400 and journal()[-1]["act"] == "signin.end")
    # with the company account
    v, q, s, b, back, cookies = account(groups=["Staff"]); check("the account is asked for a yes", s == 200 and "anna@firm.lv" in b and "Test &lt;b&gt;Agent" in b and not target(b), b[-700:]); ticket = hidden(b, "ticket"); s, t, h = allow(v, q, b); AN = t; check("and gets tokens", s == 200 and let_in(t["access_token"]), t)
    check("the yes counts once", req("POST", ME + "/authorize", {"ticket": ticket})[0] == 403 and req("POST", ME + "/authorize", {"ticket": "x"})[0] == 403); check("the answer of the provider counts once", req("GET", back, cookie=cookies)[0] == 403); check("the sign-in says who and how", any(x["who"] == "anna@firm.lv" and x["act"] == "signin" and "company account" in x["note"] for x in journal()))
    for name, cl in (("no group of the map", {"groups": ["others"]}), ("no groups", {"groups": None}), ("another domain", {"email": "anna@evil.lv", "groups": ["Staff"]}), ("the mail is not confirmed", {"email_verified": False, "groups": ["Staff"]})): v, q, s, b, *_ = account(**cl); check("refused: " + name, s == 403 and "ticket" not in b, (s, b[-300:]))
    idp.claims = {"groups": ["Staff"]}; v, q = wish(); s, h, b = req("GET", ME + "/authorize/sso?" + urllib.parse.urlencode(q)); ck = [x.split(";")[0] for k, x in h if k.lower() == "set-cookie"]; back = head(req("GET", head(h, "Location"))[1], "Location"); s, h, b = req("GET", back, cookie=ck[0]); check("the answer without what was asked is a sign-in to the pages, and Staff is no admin", s == 403 and "ticket" not in b)
    s, h, b = req("GET", ME + "/admin/sso"); mine = [x.split(";")[0] for k, x in h if k.lower() == "set-cookie"]; back = head(req("GET", head(h, "Location"))[1], "Location"); s, h, b = req("GET", back, cookie=mine[0] + "; " + ck[1]); check("what another sign-in asked for does not stick to this one", s == 403 and "ticket" not in b)
    idp.claims = {"groups": ["KI-Admins"]}; s, h, b = req("GET", ME + "/admin/sso"); mine = head(h, "Set-Cookie").split(";")[0]; s, h, b = req("GET", head(req("GET", head(h, "Location"))[1], "Location"), cookie=mine); check("a group with the flag admin opens the pages", s == 200 and "Go on" in b or "url=/admin" in b, b[-300:])
    v, q, s, b, *_ = account(groups=["KI-Admins"]); t = allow(v, q, b)[1]; AD = t; check("the agent of an admin opens no pages", req("POST", ME + "/admin/login", {"key": t["access_token"]})[0] == 401)
    v, q, s, b, *_ = account(email="c@firm.lv", groups=["Staff", "Contractors"]); CO = allow(v, q, b)[1]
    if DB:
        check("Staff sees its project only", sees(AN["access_token"]) == "joined", sees(AN["access_token"])); check("* sees everything", len(sees(AD["access_token"]).split(", ")) > 5); check("two groups add up", sees(CO["access_token"]) == "crews, joined", sees(CO["access_token"]))
        r = call(AN["access_token"], "code_read", {"path": "joined:src/mcp.ts", "lines": 3}); n = call(CO["access_token"], "code_read", {"path": "joined:src/mcp.ts", "lines": 3}); check("no-source takes the code away", r[0] == 200 and (n[0] != 200 or "source" in n[1]) and r[1] != n[1], (r, n)); check("a project that is not named is not there", "librarian:" not in call(AN["access_token"], "search", {"q": "wiki schema", "project": "librarian"})[1])
        k = sign_in(KEYS["dev"]); check("with a key: what the key sees", sees(k["access_token"]) == "joined"); check("an account writes nothing into the inbox", call(AD["access_token"], "inbox_put", {"name": "a.md", "content": "x"})[0] == 422)
        init = lambda tok: req("POST", ME + "/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}), Authorization="Bearer " + tok, **MCP); check("MCP itself takes the token", init(AN["access_token"])[0] == 200)
    idp.srv.shutdown(); idp.srv.server_close(); start(); s, h, b = req("GET", ME + "/authorize/sso?" + urllib.parse.urlencode(wish()[1])); check("the provider is down: the page of the agent, and a key still works", s == 401 and "does not answer" in b and 'action="/authorize"' in b and trade(*(lambda r: (r[0], r[1], target(r[3])))(with_key(KEYS["dev"])))[0] == 200, b[-300:])
    idp.srv = type(idp.srv)(("127.0.0.1", int(idp.base.rsplit(":", 1)[1])), idp.srv.RequestHandlerClass); idp.up()
    # the map decides anew each time
    start(KI_SSO_GROUPS="ki-admins=*:admin"); check("the group left the map: out at once", not let_in(AN["access_token"]) and renew(AN["refresh_token"])[0] == 400 and let_in(AD["access_token"]))
    d = J(f.read_text())
    for x in d["all"]: x["made"] -= 8 * 86400
    f.write_text(json.dumps(d)); check("a sign-in with the account ends after 7 days", not let_in(AD["access_token"]) and renew(AD["refresh_token"])[0] == 400); start(KI_OAUTH_REFRESH_DAYS="0"); check("or never, when the owner says so", let_in(AD["access_token"]))
    c, form = admin(); s, h, b = act("/admin/journal/erase", name="anna@firm.lv", again="anna@firm.lv"); check("a person is erased with the sign-ins", s in (200, 303) and "anna@firm.lv" not in f.read_text() and not let_in(AD["access_token"]) and "anna@firm.lv" not in "".join(x.read_text() for x in S.glob("20*.jsonl")), b[-300:])
    # broken or full
    t = sign_in(KEYS["dev"]); good = f.read_text(); f.write_text("{"); check("a broken file lets no agent in, keys still work", not let_in(t["access_token"]) and let_in(KEYS["dev"]) and renew(t["refresh_token"])[0] == 503); v, q, s, b = with_key(KEYS["dev"]); check("and is not written over", trade(v, q, target(b))[0] == 503 and f.read_text() == "{"); f.write_text(good); check("mended: all goes on", let_in(t["access_token"]) and renew(t["refresh_token"])[0] == 200)
    for _ in range(25): last = sign_in(KEYS["dev"])
    check("20 sign-ins of one person at most, the newest stay", sum(x["who"] == "dev" for x in seats()) == 20 and let_in(last["access_token"]))
    start(KI_OAUTH_TOKEN_TTL="60", KI_SSO_GROUPS=None, KI_SSO_ADMINS="anna@firm.lv"); t = sign_in(KEYS["dev"]); check("the life of a token is a setting", t["expires_in"] == 60); b = ask(wish()[1])[2]; check("no group map: with a key only", "Sign in with" not in b and 'name="key"' in b)
    start(KI_LOCAL_LOGIN="off"); b = ask(wish()[1])[2]; check("keys off: the company account only", "Sign in with" in b and 'name="key"' not in b and req("POST", ME + "/authorize", {"ask": urllib.parse.urlencode(wish()[1]), "key": KEYS["dev"]})[0] == 401)
    # off
    for name, o, word in (("KI_OAUTH=off", {"KI_OAUTH": "off"}, ""), ("no public address", {"KI_PUBLIC_URL": None}, ""), ("a plain http address", {"KI_PUBLIC_URL": "http://192.168.0.5:8901"}, "https"), ("an address with a path", {"KI_PUBLIC_URL": "https://a.example/ki"}, "path")):
        start(**o); s, h, b = req("POST", ME + "/mcp", "{}", **MCP); check("off: " + name, head(h, "WWW-Authenticate") == "Bearer" and ask(wish()[1])[0] == 404 and req("GET", ME + "/.well-known/oauth-protected-resource")[0] == 404 and register()[0] == 404 and not let_in(last["access_token"]) and let_in(KEYS["dev"]) and word in logs[-1].read_text(), logs[-1].read_text())
    for name, o, word in (("a flag nobody knows", {"KI_SSO_GROUPS": "a=*:root"}, "unknown flag"), ("everybody of the whole world", {"KI_SSO_GROUPS": "*=joined", "KI_SSO_EMAIL_DOMAINS": None}, "EMAIL_DOMAINS"), ("a file that is not there", {"KI_SSO_GROUPS_FILE": "/nosuch"}, "cannot be read")): start(**{"KI_SSO_ADMINS": "anna@firm.lv", **o}); b = ask(wish()[1])[2]; check("a wrong map opens nothing: " + name, "Sign in with" not in b and word in logs[-1].read_text(), logs[-1].read_text())
    (T / "g.toml").write_text('[groups."Team; One"]\nprojects = ["joined"]\n'); start(KI_SSO_GROUPS=None, KI_SSO_GROUPS_FILE=str(T / "g.toml"), KI_SSO_EMAIL_CLAIM="upn", KI_SSO_TRUST_EMAIL="on"); v, q, s, b, *_ = account(groups=["team; one"], upn="Peter@firm.lv"); check("the map from a file, the mail from another claim", s == 200 and "peter@firm.lv" in b, b[-300:])
    start(KI_SSO_EMAIL_CLAIM="upn"); v, q, s, b, *_ = account(groups=["staff"], upn="peter@firm.lv"); check("a claim the provider does not vouch for is refused", s == 403)
    check("no token stands in a log", not any(re.search(r"kb[ocr]_[0-9a-f]{20}", x.read_text()) for x in [*logs, *S.glob("*.jsonl")]))
finally: stop()
print("all passed" if not bad else f"{len(bad)} FAILED: {bad}"); sys.exit(1 if bad else 0)
