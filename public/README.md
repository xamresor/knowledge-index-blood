# Knowledge Index in Blood, 0.5.2 alpha

The Knowledge Index server rewritten in [Blood](https://github.com/anomalyco/blood). It runs next to the Knowledge Index
you already have, reads the same index and changes nothing in it. Your usual server stays on its own port.

What it does, what it lacks and the measurements: https://knowledge-index.sereda.lv/blood

## You need

- Linux on x86-64 with Docker Compose
- a running Knowledge Index 0.23 or newer (0.25 for the full speed of exact text) with a finished build: https://knowledge-index.sereda.lv/getting-started

## Start

In the folder that holds `compose.postgres.yml` and `.env`:

```
curl -fsSLO https://knowledge-index.sereda.lv/download/ki-blood-0.5.2-linux-x64.tar.gz
tar xzf ki-blood-0.5.2-linux-x64.tar.gz
sh ki-blood/setup.sh
```

The script makes a database user that can only read, adds its password to `.env`, makes a key and starts two containers:
the server and the sandbox for `run_code`. It prints the key once. The port is 8901, on this machine only. Another port:
`KI_BLOOD_PORT=8902` in `.env`.

Exact search (`grep`) and reading need the text of the code and the documents in the database. Those are two free add-ons of
the build:

```
docker compose -f compose.postgres.yml exec ki ki addon on code-grep
docker compose -f compose.postgres.yml exec ki ki addon on docs-text
docker compose -f compose.postgres.yml exec ki ki build
```

The script reminds you if one is off. Until then the server says so instead of answering "no matches". `co_change` and
`co_change_gaps` need the add-on `co-change`.

## Admin pages and journal

http://127.0.0.1:8901/admin opens with the admin key that the script printed. There you see how many questions were asked, by
whom, how fast they were answered and how many failed. You make a key for a colleague, choose the projects it sees and the day it
ends, and switch it off. That works at once, without a restart. The admin key itself reads nothing from the index.

The journal keeps each question: time, name of the key, tool, project or file, milliseconds, how it ended. It also keeps
sign-ins, refused keys and every change of a key. The words of a question are not kept unless you set
`KI_BLOOD_JOURNAL_WORDS=true`; tell your people if you do. A name of a file or a symbol that was asked for is kept, and a failed call
keeps the start of its error. Lines older than 90 days are removed (`KI_BLOOD_JOURNAL_DAYS`). You can save it as CSV.

Somebody left, or asks you to delete what you keep about them? Choose the name in the journal and open "Take ... out of the records":
every line of theirs loses the name and what it was about, and a key made here with that name and the sign-ins of their agents are deleted.

Each line holds the hash of the line before it, so a line changed or taken out by hand is seen by "Check that nothing was
changed". Somebody who can write to the volume and recounts every hash after it is not caught: for that, save the CSV elsewhere.

Lost the admin key? `docker compose -f compose.postgres.yml -f ki-blood/compose.blood.yml exec blood kib admin-key NAME` makes another.
To open the pages from other machines, put a proxy with https in front of the port.

## Sign-in with the company account

Single sign-on (OpenID Connect) opens the admin pages, and with a map of groups it gives people their projects. It is off until you set it up.

1. At your provider (Google, Microsoft Entra, Okta, Keycloak) make a web client. Its redirect address is
   `<your address>/admin/sso/callback`.
2. Put this into `.env` and start the server again:

```
KI_BLOOD_PUBLIC_URL=https://ki.firm.com
KI_BLOOD_SSO_ISSUER=https://accounts.google.com
KI_BLOOD_SSO_CLIENT_ID=...
KI_BLOOD_SSO_CLIENT_SECRET=...
KI_BLOOD_SSO_EMAIL_DOMAINS=firm.com
KI_BLOOD_SSO_ADMINS=anna@firm.com, group:ki admins
```

- The provider never calls this server. Your browser goes there and back, and the server itself asks the provider for a token.
  So a server inside an office network works, if it can reach the provider.
- Providers send people back to https addresses only, and to http on `localhost`. An address like `http://192.168.0.5:8901` will not do.
- `KI_BLOOD_LOCAL_LOGIN=off` takes the key away as a way in. `KI_BLOOD_SSO=off` takes the company account away and keeps its settings.
  Shut out? Change the line in `.env` and start the server again.
- Microsoft Entra does not say that a mail address is confirmed: set `KI_BLOOD_SSO_TRUST_EMAIL=on` if only your admins can change addresses.
- Groups come from the claim `groups`; for Keycloak roles set `KI_BLOOD_SSO_GROUPS_CLAIM=realm_access.roles`.
- The provider is asked at the sign-in only. A person who loses the account stays in until they sign out, for 12 hours at most, or an hour without a click.

## What the groups of the company open

```
KI_BLOOD_SSO_GROUPS=ki-admins=*:admin; ki-dev=api,web; contractors=api:no-source
```

Each entry is `group=projects`: names with commas, or `*` for everything. `admin` opens the admin pages, `no-source` takes the code away.
Somebody in several groups gets all their projects together, and one `no-source` is enough. The group `*` is everybody of your mail domains.
Names of groups with `;`, `=` or `:` go into a file, `KI_BLOOD_SSO_GROUPS_FILE=/etc/kib/groups.toml`, which lies in `ki-blood/access/`:

```
[groups."Platform; Team"]
projects = ["api", "web"]
```

It is written as in the usual Knowledge Index. A mistake in the map opens nothing, and the log says what is wrong.

## Agents that sign in through the browser

With `KI_BLOOD_PUBLIC_URL` set, an agent needs no key in its settings:

```
claude mcp add --transport http ki https://ki.firm.com/mcp
```

Then `/mcp`, `ki`, Authenticate. The browser opens, you sign in with the company account or paste your key, and the agent gets tokens of its own.
It sees what your groups or your key may see, asked anew at every question: switch off the key or change the map, and the agent is out at once.

- An admin sees every such sign-in under "People and keys" and can end it there.
- The provider tells the groups at the sign-in only. So a sign-in with the company account lasts 7 days (`KI_BLOOD_OAUTH_REFRESH_DAYS`): somebody
  who left the company is out after that at the latest. One with a key lasts as long as the key.
- A token works for 8 hours and the agent renews it by itself. If a used one comes again, somebody has a copy, and the sign-in ends.
- Only programs on the person's own computer can do this. A service on the internet, such as claude.ai in the browser, cannot.
- The address must be https (http only on `localhost`) and without a path. The proxy must pass `/mcp`, `/authorize`, `/token`, `/register`, `/.well-known/` and `/admin/sso`.
- `KI_BLOOD_OAUTH=off` switches it off.

## Rights from GitHub, GitLab, Bitbucket or Gitea

Who may read a repository on the code host sees its project here. Your usual Knowledge Index asks the host every 15 minutes and keeps
the answer in the database; this server reads that answer and never talks to the host. So set it up there first:
https://knowledge-index.sereda.lv/server#access-from-the-git-host. It works for projects that come from a `[[source]]` block.

1. `KI_HOST_ACCESS=on` in `.env`, then start both servers again.
2. Give each key its accounts, on the admin page or in the access file: `"logins": ["github:octocat", "git.example.com:ann"]`.
   Write `github:`, `gitlab:` and `bitbucket:` for the public hosts, and the name of the host for your own server. A mail address
   works for GitLab and Bitbucket (`KI_HOST_ACCESS_EMAILS`).

What the host gives is added to the projects chosen here. With `KI_HOST_ACCESS_MODE=host-only` a project from a host needs both, for a
key that sees everything, too. If a host has not answered for 24 hours (`KI_HOST_ACCESS_STALE_HOURS`), it opens nothing, and the page
"People and keys" says so. Somebody who loses the repository loses the project at the next answer of the host.

Did you run `setup.sh` before this was there? Running it again makes the view it needs, and a new key for your agent.

## Keys in a file

Keys made on the admin pages need none of this. `ki-blood/access/access.json` holds one line per key: a name, the SHA-256 of the key and the projects it may see.
`["*"]` is everything. Anything not named stays hidden.

```
{"tokens": [
  {"name": "me", "sha256": "...", "projects": ["*"]},
  {"name": "contractor", "sha256": "...", "projects": ["shop-web"]}
]}
```

The hash of a key: `printf %s "the key" | sha256sum`. Then `docker restart` the blood container.

## Settings, in `.env`

`KI_BLOOD_PORT` (8901), `KI_BLOOD_DESKS` (2 processes), `KI_BLOOD_WORKERS` (6 questions each), `KI_BLOOD_LOG` (info),
`KI_BLOOD_DEBUG` (false), `KI_BLOOD_JOURNAL_DAYS` (90), `KI_BLOOD_JOURNAL_WORDS` (false). Keep processes x questions + 1 below 20, the connection limit of the database user.

What an answer looks like: `KI_BLOOD_PAGE_CHARS` (6000), `KI_BLOOD_DOCS_BRIEF` (off; on: one line per document),
`KI_BLOOD_DOCS_REFUSE` (on: says "not found" when no document answers), `KI_BLOOD_DOCS_WHOLE_CHARS` (8000),
`KI_BLOOD_DOCS_READ_LINES` (40), `KI_BLOOD_ALIASES` (a file with old and new names, for example `/etc/kib/aliases.toml`, which lies in
`ki-blood/access/`).

```
[[alias]]
from = "oldshop"
to = "shop-web"
```

What it lets out: `KI_BLOOD_TOOLS_OFF` (names of tools, with commas), `KI_BLOOD_NO_SOURCE` (on: nobody reads code, only names, files and
lines), `KI_BLOOD_CODE_LINES_PER_DAY` (lines of code one key reads in a day, no limit), `KI_BLOOD_CODE_FILES_ALERT` (200 files an hour,
then a line in the log and the journal), `KI_BLOOD_CALL_LIMIT` (600 questions a minute), `KI_BLOOD_BATCH_MAX` (10),
`KI_BLOOD_RUN_CALLS` (30), `KI_BLOOD_RUN_SECONDS` (20), `KI_BLOOD_RUN_MAX_OUTPUT` (60000), `KI_BLOOD_MCP_SKILLS` (on).
`KI_BLOOD_RECEIPT_KEY` with 32 characters or more puts a keyed sum under each answer. One key without source code: `"source": false`
in its line of the access file, or the box on the admin page.

## Known gaps

Saving files with `inbox_put` is off here. Also missing: people from the company directory (SCIM) and the paid add-ons. With `KI_VECTOR_KEY` set the search goes by words only. The whole comparison with the
Python server: https://github.com/xamresor/knowledge-index-blood/blob/main/docs/parity.md

It may crash. It starts again by itself and writes why: `docker compose -f compose.postgres.yml -f ki-blood/compose.blood.yml logs blood`.

## Tell me what broke

https://knowledge-index.sereda.lv/feedback. The question you asked and the lines of the log around it help the most.

## Remove

```
docker compose -f compose.postgres.yml -f ki-blood/compose.blood.yml rm -sfv blood blood-sandbox
docker compose -f compose.postgres.yml exec db psql -U ki -d ki -c "DROP OWNED BY ki_reader; DROP ROLE ki_reader"
docker volume ls -q | grep ki-blood-state | xargs docker volume rm   # the journal and the keys
rm -r ki-blood
```

## Terms

AGPL-3.0-or-later: https://github.com/xamresor/knowledge-index-blood holds the source and the license. The tools `co_change`,
`co_change_gaps` and `api_breaking` are under the Business Source License 1.1 (`LICENSE-ADDONS`): free for personal and
non-commercial use, a company that uses them in its work needs a license. It is a test version and comes without any warranty.
Parts by others: `NOTICES.md`.
