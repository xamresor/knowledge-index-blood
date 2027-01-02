# The same server twice: Python and Blood

Both servers read one Postgres index and should answer alike. This list compares what an agent or an owner can use in the
[Python server](https://github.com/xamresor/postgres-knowledge-index) 0.23.3 with this one. State of 2027-01-02.

- **same**: was here already and does the same.
- **ported**: added on 2027-01-02, with a test in `tests/test_parity.py`.
- **differs**: both have it, with the difference named.
- **left out**: with the reason.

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
| OAuth for agents | left out | not part of this work |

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

## Only here

`depth` of `graph_affected`, `inbox_list` and `inbox_put`, the admin pages with the journal, single sign-on, the second try
after a crash.

## How it was compared

`tests/test_parity.py` makes up its own small index and asks each new argument twice, with a key that sees all and with one
that must learn nothing of the rest. Besides, both servers were asked the same questions over one real index of 325 documents:
the documents of `search`, their order and the refusals were the same for a key that sees everything
(32 questions in five settings). A limited key asked 140 questions of all kinds there, and no answer named a place it may not see.
