#!/bin/sh
# For a client that speaks stdio, and for directories that start a server to read its tools (Glama): starts the server on
# this machine and joins stdin and stdout to it. Needs Node for mcp-remote. KIB is the program, `kib` by default.
# Without KI_DB_URL and KI_EMBED_URL the server tells its tools and answers no question about code.
set -eu
DIR=$(mktemp -d); KEY=$(head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n'); PORT=${KI_PORT:-8901}
HASH=$(printf %s "$KEY" | sha256sum | cut -d' ' -f1)
# a key for this run only, and the file keeps its hash
printf '{"tokens": [{"name": "local", "sha256": "%s", "projects": ["*"]}]}\n' "$HASH" > "$DIR/access.json"
export KI_ACCESS="$DIR/access.json" KI_PORT="$PORT" KI_DB_URL="${KI_DB_URL:-postgres://none:none@127.0.0.1:1/none}" KI_EMBED_URL="${KI_EMBED_URL:-http://127.0.0.1:1}"
"${KIB:-kib}" >&2 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null; rm -rf "$DIR"' EXIT INT TERM
i=0; until curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -lt 100 ] && kill -0 $SERVER 2>/dev/null || { echo "stdio: the server did not start" >&2; exit 1; }; sleep 0.1
done
AUTH="Bearer $KEY" mcp-remote "http://127.0.0.1:$PORT/mcp" --allow-http --transport http-only --header 'Authorization:${AUTH}'
