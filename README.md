# Knowledge Index in Blood

Alpha, 0.5.2. The [Knowledge Index](https://knowledge-index.sereda.lv/blood) server written in
[Blood](https://github.com/anomalyco/blood). It answers the MCP questions of AI agents from the index that lies in Postgres.
One database and one set of vectors serve every key, and each key sees its own part.

This is a program of its own, next to the one in Python ([postgres-knowledge-index](https://github.com/xamresor/postgres-knowledge-index)).
The index is still built by the Python version.

| In Blood (here) | Not in Blood |
|---|---|
| the MCP server, keys and rights, word search (BM25, stemmer), joining with vectors, code ranking, graph, maps, paths, review of a diff, history, grep, reading, batches, cleaning of answers, admin pages, journal, single sign-on, sign-in of agents through the browser | building the index (Python, tree-sitter), Postgres with pgvector, the model that makes vectors, the sandbox where `run_code` runs (Node) |

## Install

Linux on x86-64, Docker Compose and a running Knowledge Index 0.23 or newer (0.25 for the full speed of exact text). In the folder with `compose.postgres.yml` and `.env`:

```
curl -fsSLO https://knowledge-index.sereda.lv/download/ki-blood-0.5.2-linux-x64.tar.gz
tar xzf ki-blood-0.5.2-linux-x64.tar.gz
sh ki-blood/setup.sh
```

Settings, admin pages, sign-in with the company account, how to remove it: [public/README.md](public/README.md).

A client that speaks only stdio, or a directory that starts the server to read its tools: [public/stdio.sh](public/stdio.sh) starts the server on
your machine and joins stdin and stdout to it (Node and `mcp-remote` needed).

## Build

Blood 0.0.30 and clang 21 on Linux.

```
blood check --all-errors
blood test
blood build kib.main --release -o out-kib
KIB_TEST_DB=postgres://login:password@127.0.0.1:5432/db python3 tests/test_parity.py ./out-kib
python3 tests/test_parity_list.py ../knowledge-index-pg   # every setting of the Python server is named in docs/parity.md
```

`test_parity.py` needs a Postgres with pgvector and pg_trgm. It makes a schema of its own there and removes it.

`public/build.sh` packs the archive. `KIB_DOWNLOAD` names the folder it goes to.

## Files

- `main.blood` start of the front and of a desk, search, batches, pages of an answer
- `guard.blood` the processes: keeping them alive, handing a call over, the second try, what the asker is told
- `log.blood` the levels and the line
- `tools.blood` `specs()`: the list of tools and their arguments, checks of a call, the instructions for the client
- `memory.blood` the graph of the last build in memory, shared by all threads, read again when the build number changes
- `ways.blood` `graph_path`, `graph_routes`; `map.blood` `repo_map`; `review.blood` `review_context`;
  `api_breaking.blood` `api_breaking`; `co_change.blood` `co_change`, `co_change_gaps`; `facts.blood` `file_info`, `connections`, `problems`
- `inbox.blood` the only place that writes, for tokens with `"write": true`; `program.blood` `run_code`: talks to the
  sandbox over a Unix socket, each `ki()` inside is checked with the caller's own rights
- `access.blood` tokens (SHA-256 only) and what each may see; not named = hidden
- `office/` a package of its own, also for the panel of Stem Cell: `journal.blood` (a file a day, each line with the hash of the
  one before), `keys.blood` (keys.json), `door.blood` (sign-in, sessions, headers), `look.blood` (the page)
- `admin.blood` the pages under `/admin`; `journal.blood` what is kept of a call
- `store.blood` SQL, the list of documents a token may read; `embed.blood` the vector of a question
- `lex.blood`, `docs.blood` word search and ranking; `code.blood` code search; `graph.blood` graph, routes
- `grep.blood` exact text, reading; `accents.blood` "Jurmala" finds "Jūrmala" (documents only); `pages.blood` pages
  and cursors: a cursor holds the question, not a place in memory, so rights are checked anew on every page
- `names.blood` short names of documents; `parts.blood` headings and sections; `alias.blood` old names of things
- `origin.blood` `provenance`, the outcome and the receipt in `_meta`; `meter.blood` lines of code a day, files an hour, questions
  a minute; `skills.blood` skills over MCP, `skills/ki/SKILL.md` is the one shipped
- `clean.blood` keys and invisible characters out of every answer

## Processes, crashes, log

Blood stops a process on a trap and nothing in the process can catch it. So the program starts itself again as
`kib desk PORT PARENT NUMBER`: `KI_DESKS` working processes (2) and one reserve, each with `KI_WORKERS` threads (6), on
127.0.0.1 only. The front speaks MCP, keeps the sessions and hands each call to the desk with the fewest. A desk checks
the token itself. Keep `KI_DESKS` x `KI_WORKERS` + 1 below the connection limit of `ki_reader` (20 in `public/setup.sh`).

- A call lost in a crash is asked once more at the reserve, one at a time, so the others who lost theirs get answers and
  only the question that breaks the reserve too is told "Something broke on the server".
- `inbox_put` is not repeated: the asker is told it is not known whether the file was saved.
- Wrong arguments, a lost database, vector server or sandbox break no process: the asker reads a plain sentence.
- Not covered: the front itself, Docker, the machine. Docker starts the front again in about half a second.
- `KI_DEBUG=true`: a token that sees everything reads the whole error, with the place in the code. Limited tokens never do.
- `KI_LOG` = `debug`, `info` (usual), `warn`, `error`. One line: time, level, process, `#number` of the question, who,
  tool, ms. The words of a question are written at `debug` only; keys are cut out of every line.

## Admin pages and journal

`KI_STATE` is a folder the server may write to. Without it there is no journal and `/admin` is off.

- `kib admin-key NAME` makes the first key and prints it once.
  It opens the pages and no project, so an agent that gets hold of it still reads nothing, but it could make keys: never give it to an agent.
- Keys made on the pages are in `keys.json` (hashes only). The access file stays read-only; its names can be switched off on the
  page (`blocked`). Every process looks at the file's time on each call, so a change works at once. A `keys.json` that cannot
  be read lets nobody in.
- The journal keeps time, name, tool, place (`PLACES` in `journal.blood`), ms, end; calls inside `batch` and `run_code` have
  lines of their own. Words of a question only with `KI_JOURNAL_WORDS=true`. `KI_JOURNAL_DAYS` = 90.
- The chain of hashes shows a line changed or removed by hand. It does not stop somebody who recounts all of them, and a whole
  first day taken away looks like the retention at work. A journal that cannot be written stops no question; the page says so.
- Over plain http the admin key can be overheard, like every other key. Put a proxy with https in front when others open the pages.

Rights are applied before the search, not after: hidden documents are not ranked, not counted in the word
statistics and not reported as left out.

A key with `"source": false` gets names, files and lines but no code; `KI_NO_SOURCE=on` does that to all. `KI_CODE_LINES_PER_DAY`
limits the lines of code a key reads in a day. Settings that change answers: [public/README.md](public/README.md).

An argument or a word a tool does not know is refused, never dropped. `specs()` in `tools.blood` is the one list: the
client is told from it and calls are checked against it.

## Single sign-on (0.4.0)

`office/sso.blood`, shared with the panel of [Stem Cell in Blood](https://stemcell.sereda.lv/blood/) (`PANEL_...` there, `KI_...` here): OpenID Connect, code flow, PKCE, state and nonce
from one random number in a cookie of the browser, so the server keeps nothing between the two steps. Settings and how to: `public/README.md`.

- Two switches that do not touch each other: `KI_SSO=off` and `KI_LOCAL_LOGIN=off`. A wrong word in a switch or a wrong setting shuts that door, the log says why.
- Checked: RS256/384/512 and ES256 (the crypto is aws-lc), issuer, audience, `azp`, times with 60 s of slack, nonce, confirmed mail, domain, list.
  Not accepted: `none`, HMAC, RSA below 2048 bits, EdDSA, PSS.
- A session of a company account carries the rights of its sign-in: nobody asks the provider again. 12 hours at most, an hour idle.
- It opens the admin pages (`KI_SSO_ADMINS`, or a group with `admin`), and through the map of groups (`groups.blood`, `KI_SSO_GROUPS`) the projects for an agent.
- After the way back the server shows a page that goes on by itself and does not redirect: a strict cookie is not sent along a redirect from another site.
- Blood 0.0.30 has no reader of key sets (JWKS) yet, the next release has one: `key_for` and `signed` can go then.
- `python3 tests/test_sso.py kib`: 85 checks with a provider that cheats, and a click-through in Chrome. It needs no index and no real account.

## Sign-in of agents (0.5.0)

`oauth.blood` is the protocol, `signins.blood` the store. MCP authorization with OAuth 2.1: the 401 names the metadata of the resource (RFC 9728), then the
metadata of the server (RFC 8414), registration (RFC 7591), code with PKCE S256, `iss` in the answer (RFC 9207), refresh tokens that work once.

- On when `KI_PUBLIC_URL` is set. Public clients on the person's own computer only: a code goes to `localhost`, `127.0.0.1` or `[::1]`.
- Nothing is kept for a stranger. The id of a program is its registration, and a sign-in that waits for the provider lies in a cookie of the browser. So there is no list to fill.
- `signins.json` holds SHA-256 sums, never a token. The front writes it, the desks read it when it changes. One that cannot be read lets no agent in and is not written over.
- A sign-in keeps who and the groups, and not the rights: those come from the key or the map at every question. It never opens the admin pages.
- After the company account the person is asked for a yes: the provider may let a browser through without a word, so a foreign page could have begun it.
- Every refresh token names its sign-in, so a used one is known as long as the sign-in lives. It ends the sign-in, but for 60 s it gives a pair of its own: two sessions may renew at once.
- Missing: Client ID Metadata Documents, the newer way to register. Registration as it is here is deprecated in the MCP spec of 2026-07-28 and still allowed.
- `python3 tests/test_oauth.py`: 91 checks with the same provider; with `KI_DB_URL` and `KI_EMBED_URL` of an index it also asks what each one sees.
  Tried with the official Python client (mcp 2.4.1) and by hand in Chrome. Not tried: a real company.

## Known gaps

- Against the Python server, row by row: [docs/parity.md](docs/parity.md). Missing: people from the company directory (SCIM), `KI_VECTOR_KEY`, the paid add-ons.
- After a crash the new process reads the graph again, so answers are late for some seconds under load (the slowest of
  315 with six kills in ten seconds: 7 s). Nobody is called when a process crashes: it is only in the log.
- The sandbox server comes from `../knowledge-index-pg`; `deploy.sh` corrects its limits (dash takes one per `ulimit`).
- `inbox_put` was tried with a real file on the laptop only; at home only that the folder can be written.
- Blood is 0.0.30, an early version: the language may change under us.

## License

AGPL-3.0-or-later, see [LICENSE](LICENSE), except two files. `co_change.blood` (the tools `co_change` and `co_change_gaps`) and
`api_breaking.blood` (`api_breaking`) are under the Business Source License 1.1, see [LICENSE-ADDONS](LICENSE-ADDONS): free for
personal and non-commercial use, a company that uses them in its work needs a license from SIA Mariman. It is the same split as
in the [Python version](https://knowledge-index.sereda.lv/licenses). Parts by others: [public/NOTICES.md](public/NOTICES.md).
