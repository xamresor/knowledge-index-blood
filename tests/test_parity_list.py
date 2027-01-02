"""Is every setting of the Python server named in docs/parity.md? It reads them out of that server's documentation, so a part
nobody compared shows up here and not months later. `KI_OAUTH_*` on the page stands for all that begin so.

  python3 tests/test_parity_list.py ../knowledge-index-pg"""
import pathlib, re, sys
there, here = pathlib.Path(sys.argv[1]), pathlib.Path(__file__).resolve().parent.parent
NAME = r"\bKI_[A-Z0-9_]*[A-Z0-9]\b"
# of the compose files and of the page about this server; none is a setting of the Python program
OURS = {"KI_ACCESS", "KI_DB_URL", "KI_PORT", "KI_DESKS", "KI_WORKERS", "KI_STATE", "KI_SOURCES", "KI_COCHANGE", "KI_SSO_ADMINS", "KI_SSO_CLIENT_SECRET_FILE",
        "KI_AUTH_URL", "KI_BIND", "KI_IMAGE", "KI_CODE_DIR", "KI_CONFIG_DIR", "KI_DB_NAME", "KI_DB_USER", "KI_DB_PASSWORD"}
docs = [f for f in sorted((there / "docs").glob("*.md")) if f.name != "changelog.md"]
if len(docs) < 10: sys.exit(f"no documentation of the Python server in {there}/docs")
found = {}
for f in docs:
    for name in re.findall(NAME, f.read_text()): found.setdefault(name, f.name)
page = (here / "docs/parity.md").read_text(); named = set(re.findall(NAME, page)); heads = tuple(re.findall(r"\b(KI_[A-Z0-9_]+_)\*", page))
lost = sorted(n for n in found if n not in named | OURS and not n.startswith(heads) and not n.startswith("KI_BLOOD_"))
print(f"{len(found)} settings in {len(docs)} documents, not named in docs/parity.md: {len(lost)}")
for n in lost: print(f"  {n} ({found[n]})")
sys.exit(bool(lost))
