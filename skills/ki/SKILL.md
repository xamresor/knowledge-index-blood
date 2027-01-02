---
name: ki
description: "Ask the Knowledge Index (the `ki` MCP server) before you grep: how a feature works across repositories, which controller serves a frontend call, what breaks if a symbol changes, how A reaches B, where a topic is written about."
---

# Knowledge Index

One index over the code and the documents of several projects. It reads; the one tool that writes is `inbox_put`.
The index is as old as its last build: check a claim against the file before you rely on it.

## Which tool

| You want | Tool |
|---|---|
| an endpoint and who calls it | `contracts_search` with the method, the path or the controller |
| one symbol and its neighbours | `graph_explain` |
| who calls X, what breaks if X changes | `graph_affected` |
| how A reaches B | `graph_routes` (several ways, with the routes they cross), `graph_path` (the shortest) |
| how something works, a free question | `search`, `domain`: `code`, `docs` or `both` |
| an exact text: a field, a setting, an error, a number | `grep`; not for callers |
| the same check over a list of documents | `grep` with `docs`: one line for each |
| a part of a document | `docs_get` with `name:line`, `name:10-40` or a `section` |
| a part of a code file | `code_read` with `project:path:line` |
| a diff to review | `review_context` with the text of `git diff` |
| files that change together, a contract that breaks | `co_change`, `co_change_gaps`, `api_breaking` |
| which services talk to each other, gaps the index found | `connections`, `problems` |
| a project you do not know | `repo_map` |
| several lookups that do not depend on each other | `batch` |
| a lookup that needs the answer of another, or a filter over a long answer | `run_code` |

## Use it well

1. Start here, not with a text search, when you do not know the file yet. Tell a sub-agent to do the same: it will not by itself.
2. A short name can fit many symbols. The answer then lists them with project and place: take one as `project:Name`.
3. Documents, cheapest first: `grep`, `search` with `detail: false`, then `docs_get` at the line of a hit.
4. `[not found` in front of documents means that no document answers. The hits below it are only the nearest ones.
5. A long answer comes in pages and ends with a `cursor`. Pass it alone to read on.
6. `search` cuts its code part to `budget` tokens (1500) and says so. Raise it, or ask `graph_explain` about one symbol.
7. Each edge ends with its origin: `scip` checked by a compiler index, `ext` from the syntax, `inf` matched by name and can be
   wrong, `der` derived by the index. `in_domain` only puts a symbol into its domain, it is no dependency.
8. `provenance: "git"` (or `blame`, `file`, `index`, `all`) adds the last commit, size and sum of the files an answer comes from.
9. The tools are not in your list? Some programs load them on demand: look for `ki` in the search for tools.
