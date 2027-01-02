#!/bin/sh
# Starts the Knowledge Index server in Blood next to a Knowledge Index you already run.
# Run it in the folder of compose.postgres.yml and .env:   sh ki-blood/setup.sh
# It makes a database user that can only read, a key for your agent, one for the admin pages, and starts two containers. Run it again to get a new key.
set -eu
say() { printf '%s\n' "$*"; }
stop() { say "setup: $*" >&2; exit 1; }
HERE=$(cd "$(dirname "$0")" && pwd)
MAIN=${KI_COMPOSE:-compose.postgres.yml}
[ -f "$MAIN" ] && [ -f .env ] || stop "run it in the folder that holds $MAIN and .env of your Knowledge Index"
[ "$(uname -m)" = x86_64 ] || stop "this file is for x86-64 Linux, this machine is $(uname -m)"
[ "$HERE" = "$(pwd)/ki-blood" ] || stop "unpack the archive here, so that the folder is $(pwd)/ki-blood"
main() { docker compose -f "$MAIN" "$@"; }
both() { docker compose -f "$MAIN" -f ki-blood/compose.blood.yml "$@"; }
setting() { sed -n "s/^$1=//p" .env | tail -1; }
secret() { head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n'; }

USER_=$(setting KI_DB_USER); USER_=${USER_:-ki}
NAME=$(setting KI_DB_NAME); NAME=${NAME:-ki}
sql() { main exec -T db psql -U "$USER_" -d "$NAME" -v ON_ERROR_STOP=1 -qAt; }
BUILD=$(echo "SELECT value FROM ki.meta WHERE key = 'graph_build'" | sql 2>/dev/null) || stop "no index in the database: start Knowledge Index 0.23 or newer and let it build first"
[ -n "$BUILD" ] || stop "the index is not built yet: docker compose -f $MAIN exec ki ki build"

umask 077
PASS=$(secret); KEY=$(secret)
sql <<SQL
DO \$\$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ki_reader') THEN CREATE ROLE ki_reader LOGIN; END IF; END \$\$;
ALTER ROLE ki_reader PASSWORD '$PASS' CONNECTION LIMIT 20;
ALTER ROLE ki_reader SET default_transaction_read_only = on;
ALTER ROLE ki_reader SET search_path = ki, public;
ALTER ROLE ki_reader SET statement_timeout = '20s';
GRANT CONNECT ON DATABASE "$NAME" TO ki_reader;
GRANT USAGE ON SCHEMA ki TO ki_reader;
GRANT SELECT ON ki.doc_documents, ki.doc_content, ki.doc_chunks, ki.doc_postings, ki.doc_lengths, ki.nodes, ki.edges, ki.code_files, ki.index_rows, ki.meta, ki.builds, ki.doc_words TO ki_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE "$USER_" IN SCHEMA ki GRANT SELECT ON TABLES TO ki_reader;
-- who may read a repository on the code host: this one row, not the table, which holds other settings too
DO \$\$ BEGIN IF to_regclass('ki.state_kv') IS NOT NULL THEN EXECUTE 'CREATE OR REPLACE VIEW ki.host_access AS SELECT value FROM ki.state_kv WHERE key = ''host_access'''; GRANT SELECT ON ki.host_access TO ki_reader; END IF; END \$\$;
SQL
grep -v '^KI_BLOOD_DB_PASSWORD=' .env > .env.new; echo "KI_BLOOD_DB_PASSWORD=$PASS" >> .env.new; cat .env.new > .env; rm .env.new

# only the hash of the key is kept
HASH=$(printf %s "$KEY" | sha256sum | cut -d' ' -f1)
umask 022; mkdir -p ki-blood/access
printf '{"tokens": [{"name": "me", "sha256": "%s", "projects": ["*"]}]}\n' "$HASH" > ki-blood/access/access.json
# the shell in the image takes one limit per ulimit: split them, or the programs of run_code run without limits
main run --rm --no-deps -T --entrypoint cat ki /opt/ki/sandbox/socket-server.mjs |
  sed 's/ulimit -t ${CPU} -n 64`/ulimit -t ${CPU}; ulimit -n 64`/; s/` -d ${DATA_MB/`; ulimit -d ${DATA_MB/' > ki-blood/socket-server.mjs
[ -s ki-blood/socket-server.mjs ] || stop "could not read the sandbox out of the image"

both up -d --build --no-deps --force-recreate blood-sandbox blood
PORT=$(setting KI_BLOOD_PORT); PORT=${PORT:-8901}
i=0; until curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null 2>&1; do i=$((i + 1)); [ $i -lt 40 ] || { both logs --tail 20 blood; stop "the server did not answer on port $PORT"; }; sleep 1; done
say "It answers on http://127.0.0.1:$PORT/mcp"
say "Your key (shown once): $KEY"
if ADMIN=$(both exec -T blood kib admin-key admin 2>/dev/null); then
  say "Admin pages: http://127.0.0.1:$PORT/admin"
  say "Your admin key (shown once): $ADMIN"
else
  say "Admin pages: http://127.0.0.1:$PORT/admin, with the admin key of the first run. A new one: docker compose -f $MAIN -f ki-blood/compose.blood.yml exec blood kib admin-key NAME"
fi
say "Claude Code: claude mcp add --transport http ki-blood http://127.0.0.1:$PORT/mcp --header \"Authorization: Bearer $KEY\""
OFF=""
[ "$(echo "SELECT count(*) FROM (SELECT 1 FROM ki.code_files LIMIT 1) x" | sql)" = 1 ] || OFF="code-grep"
[ "$(echo "SELECT count(*) FROM (SELECT 1 FROM ki.doc_content WHERE doc <> '' LIMIT 1) x" | sql)" = 1 ] || OFF="$OFF docs-text"
if [ -n "$OFF" ]; then
  say ""
  say "Exact search (grep) and reading files and documents need their text in the database. Your build does not keep it yet. Switch it on:"
  for a in $OFF; do say "  docker compose -f $MAIN exec ki ki addon on $a"; done
  say "  docker compose -f $MAIN exec ki ki build"
fi
