# The same server twice: Python and Blood

Both servers read one Postgres index and should answer alike. This list compares what an agent or an owner can use in the
[Python server](https://github.com/xamresor/postgres-knowledge-index) 0.23.3 with this one. State of 2027-01-02.

- **same**: was here already and does the same.
- **ported**: added on 2027-01-02, with a test in `tests/test_parity.py`.
- **differs**: both have it, with the difference named.
- **left out**: with the reason.
- **missing**: not here yet, and somebody may need it.

What Blood can do and Python cannot is a list of its own, at the end.

## Every tool

| What | State | Notes |
|---|---|---|
| `page`, `page_length` 1000-50000, `cursor` | same | the cursor holds the question here, so rights are checked anew on every page |
| page of 6000 characters | same | `KI_PAGE_CHARS` is ported, and the schema names the number in use |
| `provenance`: `git`, `blame`, `file`, `index`, `all` | ported | `_meta["ki/provenance"]` and lines of text; a wrong word is refused with the list of good ones |
| who gets names and sums in `provenance` | differs | Python leaves them out for a key without source code. Here every limited key gets the commit without its author and no sha256: a sum confirms a guess of a small file |
| `provenance` of a document | differs | place, size, time, sum; no commit, because the list of folders the build leaves holds code only |
| the address of a repository in `provenance` | left out | it can hold a login and a password, and the reader of the index has no way to tell |
| `_meta["ki/outcome"]`: empty, timeout, error, bad-request | ported | |
| `_meta["ki/receipt"]`, `KI_RECEIPT_KEY` | ported | the check of the Python server accepts it |
| other spellings in `grep`: `-i`, `-C`, `head_limit`, `max_results`, `output_mode`, `include`, `case_insensitive` | ported | taken, not listed |
| an argument a tool does not know | same | refused by name |
| the values used when nothing is said, in the schema | ported | |
| `anthropic/alwaysLoad` on the first tools | ported | |
| private keys in an answer | differs | here also when an answer starts inside the key, after its first line |

## Tools

| Tool and argument | State | Notes |
|---|---|---|
| `search`: `q`, `domain`, `project`, `scope`, `functions` 0-5 | same | |
| `search`: `limit` 1-50 | ported | was 20 |
| `search`: `mode` auto, lex, vec, hybrid | ported | `vec` and `hybrid` are refused when the vector server is down; `auto` goes on by words and says so |
| `search`: a "quoted part" as one phrase | ported | |
| `search`: `min_score` | ported | the score is 1, 0.5, 0.33 by place, as there |
| `search`: `explain` | ported | place and points among the words, place among the vectors |
| `search`: `detail` | ported | `name:line [section] line` |
| `search`: `refuse`, `[not found` | ported | the same documents and the same refusals for 32 questions in five settings |
| `search`: a word no document holds makes the answer weak | ported | `KI_REFUSE_UNKNOWN` |
| `search`: `expand_aliases`, `KI_ALIASES` | ported | a limited key is told of a new name only when its own documents hold it; Python tells it always |
| `search`: `budget` 300-8000 | ported | the connections go first, then functions, the matches stay |
| a question of more than 10 content words | differs | both take the first 12. Python then drops the shortest until 10 are left, a limit of its first search engine, so the order can differ |
| ranking for a limited key | differs | words are counted in its own documents only. Python counts them in the whole index, so the order can differ |
| `grep`: `pattern` 1-500, `glob`, `path`, `project`, `where`, `mode`, `ignore_case` | same | |
| `grep`: `limit` for code 50, max 500 | differs | Python shows at most 20 lines of one file and does not say so |
| `grep`: `context` 0-10 | ported | |
| `grep`: every document that matches, 5 lines each, max 100 | ported | |
| `grep`: `docs`, up to 200 names | ported | takes the paths an answer about an ambiguous name offers |
| `grep`: `detail` | ported | |
| `grep`: `fold` | ported | taken, not listed, as there |
| `code_grep` | same | takes `context` and `detail`, too |
| `docs_grep` | ported | answers inside `batch` and `run_code`. A call from outside is refused: the MCP library takes listed names only, and listing it would offer one tool twice |
| `code_read`: `path`, `line`, `lines`, `path:10-40` | ported | the range was cut to its first line |
| `docs_get`: `path`, `line`, `lines`, `whole`, `name:10-40`, `name:10:5` | ported | |
| `docs_get`: `section`, also `Terms › Payment` | ported | headings without `#` in long papers, too |
| `docs_get`: a name several documents have | ported | the paths are listed, none is guessed |
| `docs_get`: a document comes whole up to 8000 characters, 40 lines at a line | same | both settings are ported |
| `graph_explain`, `graph_affected`: a name nobody has | differs | the names that hold it are listed. Python answers for one of them |
| `graph_path`, `graph_routes`, `repo_map`, `review_context`, `file_info`, `connections`, `problems` | same | |
| `contracts_search`: middleware in the answer | ported | |
| `contracts_search`: no route holds every word | ported | the nearest controllers stand in |
| `contracts_search`: routes of other projects, `KI_CONTRACTS=all` | left out | a limited key would read names of projects hidden from it |
| `co_change`, `co_change_gaps`, `api_breaking` | same | |
| `batch`: 1-10 calls, `KI_BATCH_MAX` | ported | one after another here: the calls share one connection, and the answer is the same |
| `run_code`: 30 calls, 20 s, 60000 characters | ported | `KI_RUN_CALLS`, `KI_RUN_SECONDS`, `KI_RUN_MAX_OUTPUT` |
| `version` | ported | license, source; the number of aliases for a key that sees everything |
| `docs_filter`, `docs_scan`, data dictionary, metrics, audit | left out | paid add-ons under another license; they read tables of their own builds |
| tasks for long calls (`KI_MCP_TASKS`) | left out | only `docs_scan` makes one there |

## Limits and rights

| What | State | Notes |
|---|---|---|
| a key without source code (`"source": false`) | ported | in the access file and on the admin pages; one line of each match stays, as there |
| `KI_NO_SOURCE` | ported | |
| `KI_CODE_LINES_PER_DAY` | ported | counted in the front, kept in `code-lines.json`. Calls that run at the same moment see the same rest |
| `KI_CODE_FILES_ALERT` 200 an hour | ported | a line in the log and in the journal |
| `KI_CALL_LIMIT` 600 a minute | ported | 429 with `Retry-After` |
| `KI_MAX_GRAPH_JOBS`, `KI_MAX_DOCS_JOBS`, `KI_MAX_RUN_JOBS`, `KI_JOB_WAIT` | left out | the number of desks and workers is the limit here (`KI_DESKS`, `KI_WORKERS`) |

## People, accounts and the code host

Python has these in `contrib/users` and `bin/host_access.py`. The first comparison went tool by tool and did not name them.

| What | State | Notes |
|---|---|---|
| access from GitHub, GitLab, Bitbucket and Gitea: `KI_HOST_ACCESS`, `KI_HOST_ACCESS_MODE`, `KI_HOST_ACCESS_STALE_HOURS`, `KI_HOST_ACCESS_EMAILS` | ported | the same rules over the same answer. Python asks the hosts and keeps the answer in the database; this server reads it every 5 seconds through a view that shows that one row |
| asking the hosts: `KI_HOST_ACCESS_INTERVAL`, `KI_HOST_ACCESS_MAX_WAIT`, `KI_GITHUB_TOKEN`, `KI_GITLAB_TOKEN`, `KI_BITBUCKET_TOKEN`, `KI_BITBUCKET_USER`, `KI_GITEA_TOKEN`, `KI_PLATFORM_TOKEN` | left out | stays in Python with the sync: one place holds the tokens |
| the accounts of a person | differs | on a key here (`logins` in the access file, a field on the page), on a user there |
| a mail address that matches a member of the repository | differs | it has to stand among the accounts of the key. In Python the name of a user is an address and counts by itself |
| `host-only` | differs | the list of synced projects is a file, named by `KI_SYNCED`. Without it every project needs a grant of the host |
| a key that sees everything, in `host-only` | differs | it is cut like the others, and so no longer counts as one that sees everything: the whole text of an error and the number of aliases are not for it |
| a change of rights at the host as an audit event | left out | Python writes it when it asks the hosts; the page here shows the state |
| single sign-on for the admin pages: `KI_SSO`, `KI_SSO_ISSUER`, `KI_SSO_CLIENT_ID`, `KI_SSO_CLIENT_SECRET`, `KI_SSO_EMAIL_DOMAINS`, `KI_SSO_LABEL`, `KI_SSO_SCOPES`, `KI_SSO_GROUPS_CLAIM`, `KI_SSO_TRUST_EMAIL`, `KI_LOCAL_LOGIN`, `KI_PUBLIC_URL` | same | |
| rights from the groups of the company account: `KI_SSO_GROUPS`, `KI_SSO_GROUPS_FILE`, `KI_SSO_EMAIL_CLAIM` | ported | the same writing. The map is asked at every question and not only at the sign-in; the groups of a person are those of the last sign-in in both |
| `KI_SSO_ONLY` | left out | it switches passwords off, and there are none here |
| `KI_SSO_ADMINS`, `KI_SSO_VIEWERS` | differs | only here: addresses and groups that open the admin pages, beside the map |
| sign-in of an agent through the browser: `KI_OAUTH`, `KI_OAUTH_TOKEN_TTL`, `KI_OAUTH_REUSE` | ported | here it needs `KI_PUBLIC_URL`; Python can build the address from a request |
| how long a sign-in lasts: `KI_OAUTH_REFRESH_DAYS` | differs | here 7 days from the sign-in with the company account, and a sign-in with a key has no end of its own. In Python each refresh token has its days, and the usual value is no end |
| `KI_OAUTH_SPENT_DAYS` | left out | a used refresh token is known as long as its sign-in lives |
| `KI_OAUTH_SEAL_KEY` | left out | the file of Python holds sealed tokens, the one here sums only |
| `KI_OAUTH_MAX_CLIENTS`, `KI_OAUTH_MAX_URIS`, `KI_OAUTH_MAX_URI_LENGTH`, `KI_OAUTH_MAX_TXNS`, `KI_OAUTH_TXNS_PER_CLIENT`, `KI_OAUTH_TXNS_PER_ADDRESS`, `KI_OAUTH_CLIENT_DAYS`, `KI_OAUTH_AUTHORIZE_LIMIT`, `KI_OAUTH_REGISTER_LIMIT`, `KI_OAUTH_REGISTER_LIMIT_ALL` | left out | limits of lists that are not kept here. A program has 10 addresses of 512 signs at most |
| `KI_OAUTH_TOKENS_PER_CLIENT` | differs | 50 for each sign-in and 20 sign-ins for each person, not a setting |
| users with a password and mail: `KI_SMTP_*`, `KI_RESET_PER_DAY`, `KI_SIGNIN_IDLE_DAYS`, `KI_ADMINS`, `KI_ADMIN_SESSION_IDLE`, `KI_LOGIN_LIMIT`, `KI_LOGIN_LIMIT_ALL`, `KI_LOGIN_WINDOW` | left out | here a person has a key; a page session ends after an hour without a click |
| users made by the company directory: `KI_SCIM_TOKEN` | missing | |
| rights from a program of your own: `KI_PERMISSION_URL`, `KI_LOGIN_URL`, `KI_PUBLIC_LOGIN_URL`, `KI_LOGIN_ENV`, `KI_LOGIN_TIMEOUT`, `KI_HOOK_HEADERS`, `KI_AUTH_*`, `KI_URL`, `KI_TOKEN` | missing | |
| calls sent to a log server: `KI_AUDIT_*` | missing | the journal can be saved as CSV |
| days a record is kept: `KI_JOURNAL_DAYS`, `KI_JOURNAL_WORDS` | same | `KI_JOURNAL`, `KI_RETENTION_DAYS` and `KI_RETENTION_ARGS_DAYS` belong to the usage log of Python |

## Instructions, skills, settings

| What | State | Notes |
|---|---|---|
| instructions for the client | differs | one text for all keys. Python writes the projects and kinds of documents a key sees into it; here the protocol library holds one text for each process |
| tool list by what a key can use (`KI_TOOLS_BY_CONTENT`) | left out | the same: one list for each process. A tool without data says what is missing |
| skills over MCP: `skills/list`, `skills/get`, `resources/list`, `resources/read`, `KI_MCP_SKILLS` | ported | `KI_SKILLS` names the folder; `skills/ki/SKILL.md` is the one shipped |
| `KI_TOOLS_OFF` | ported | |
| `KI_DOCS_BRIEF`, `KI_DOCS_REFUSE`, `KI_DOCS_READ_LINES`, `KI_DOCS_WHOLE_CHARS`, `KI_DOCS_PART_CHARS` | ported | for the whole server; Python can set some of them for one project in its settings table, which the reader of the index does not open |
| `KI_DOCS_GREP_LINES`, `KI_DOCS_GREP_LINE_CHARS`, `KI_DOCS_GREP_FOLD` | ported | |
| `KI_DOCS_TIMEOUT`, `KI_DOCS_GREP_TIMEOUT`, `KI_UNUSED_SCAN_SECONDS` | left out | the database user has one limit for every question, 20 s |
| `KI_DOCS_FUSION`, `KI_DOCS_LEX_SPLIT`, `KI_DOCS_MODE`, `KI_DOCS_MAX_WORDS`, `KI_DOC_BRIDGE` | left out | other ways to search. The usual value of each is what runs here |
| `KI_REBUILD_NOTE` | left out | it compares settings of the build, and the build is Python |
| `KI_DOCS_GREP_CACHE_MB`, `KI_DOCS_EXTRACT_BUDGET` | left out | texts come from the database, no PDF is opened for an answer |
| building the index, the model for vectors | left out | stay in Python |

## Pages, commands and protections

Compared on 2027-01-02 a second time, by the headings of the Python documentation.

| What | State | Notes |
|---|---|---|
| a quoted line that imitates a line of the server (`[projects: ...]`, the foot of a page) is marked with a bar | ported | here also `[provenance: ...]`, and inside `batch` and `run_code` |
| all records of one person to erase: `ki privacy erase` | ported | on the journal page, for the person chosen there. The lines stay without the name, the chain is made anew, a place that was broken before stays broken, and a key made here is deleted |
| to export: `ki privacy export` | differs | the CSV of the journal with the person chosen; acts of an admin on the person's key are not in it |
| `provenance`: `signer_fingerprint`, `state` of a file that is not as committed | ported | |
| `provenance`: `branch` of a project | left out | the list of folders the build leaves does not hold it |
| the page where a person makes their own keys | missing | the admin makes them |
| pages "Tools", "Index" with the button "Rebuild", settings and add-ons at run time, "How to" | left out | the index is built and set up in Python |
| page "Usage", the "Audit" tab | differs | the overview and the journal |
| git runs no program of an indexed folder; secrets and invisible characters are cut out of every answer | same | |
| a hidden project and one that does not exist give the same answer | same | |
| `/metrics` | left out | a paid add-on |
| the commands of `ki` | left out | they build the index; here there is `kib admin-key` |

## Every other setting of the Python server

`tests/test_parity_list.py` reads the settings out of the documentation of the Python server and fails when one is not named on this page.

| Settings | State | Notes |
|---|---|---|
| `KI_VECTOR_KEY` | missing | vectors turned with a secret key cannot be compared here. The server sees the key's fingerprint in the index, searches by words and says so; `mode: vec` is refused |
| the same under both names: `KI_LOG`, `KI_DEBUG`, `KI_INBOX`, `KI_SANDBOX_SOCKET`, `KI_EMBED_URL`, `KI_EMBED_MODEL` | same | |
| under another name here: `KI_DATABASE_URL` (`KI_DB_URL`), `KI_HTTP_PORT` (`KI_PORT`) | differs | |
| the build: `KI_EMBED_*`, `KI_EXTRACT`, `KI_EXTRACT_*`, `KI_OCR`, `KI_OCR_*`, `KI_SCIP_*`, `KI_CARDS_*`, `KI_CHUNKING`, `KI_COLLECTION`, `KI_CONFIG`, `KI_DATA`, `KI_HOME`, `KI_FORCE`, `KI_GRAPH_OUT`, `KI_IN_CODE_DOCS`, `KI_LOCAL_PATHS`, `KI_MAP`, `KI_ROUTES`, `KI_ROUTES_DIR`, `KI_TABLE_ROWS`, `KI_DOCS_NUMBER_TERMS`, `KI_SELF_DOCS_NAME`, `KI_SYNC_*`, `KI_REFRESH_*`, `KI_REBUILD`, `KI_QMD_*`, `KI_PG_*`, `KI_VENDOR_*`, `KI_ADDONS` | left out | this server reads what the build left |
| how the Python process works: `KI_WARM`, `KI_WARM_KEEPALIVE`, `KI_GRAPH_CACHE_FILES`, `KI_GRAPH_VIEWS`, `KI_ROUTE_ENGINE`, `KI_CURSOR_*`, `KI_HTTP_HOST`, `KI_HTTP_IDLE_TIMEOUT`, `KI_HTTP_PROGRESS`, `KI_SERVER`, `KI_TRUSTED_PROXIES`, `KI_SESSION_DIR`, `KI_USAGE_FILE`, `KI_SOURCE_URL`, `KI_FEEDBACK_URL` | left out | a cursor holds its question here, and nothing is kept for it |
| one tool for each: `KI_GREP`, `KI_DOCS_GREP`, `KI_DOCS_CHECK`, `KI_DOCS_HIT_SECTION`, `KI_DOCS_INSTRUCTIONS`, `KI_CONTRACT_EDGES`, `KI_PROVENANCE_VERSION` | left out | the usual value of each is what runs here; the last one is planned in Python and not there yet |
| the sandbox: `KI_SANDBOX_MAX`, `KI_SANDBOX_STRICT`, `KI_RUN_DATA_MB` | same | they belong to the sandbox service, which is the same one |
| the inbox: `KI_INBOX_MAX_MB`, `KI_INBOX_PROJECT` | left out | |
| the local HTTP API: `KI_API_TOKEN`, `KI_READ_TOKEN` | left out | `/call` takes the same keys as `/mcp` |
| paid add-ons: `KI_LICENSE`, `KI_LICENSE_PERSONAL`, `KI_METRICS`, `KI_METRICS_TOKEN`, `KI_DATADICT_DIR`, `KI_DOCS_SCAN`, `KI_SCAN_*`, `KI_JIRA_*`, `KI_SENTRY_*`, `KI_TRIAGE_PROJECTS` | left out | under another license |
| on the side of the agent: `KI_GUARD`, `KI_GUARD_*` | same | a hook of the client, it works with either server |

## Only here

`depth` of `graph_affected`, `inbox_list` and `inbox_put`, the admin pages with the journal, single sign-on, the second try
after a crash.

## How it was compared

`tests/test_parity.py` makes up its own small index and asks each new argument twice, with a key that sees all and with one
that must learn nothing of the rest. Besides, both servers were asked the same questions over one real index of 325 documents:
the documents of `search`, their order and the refusals were the same for a key that sees everything
(32 questions in five settings). A limited key asked 140 questions of all kinds there, and no answer named a place it may not see.
