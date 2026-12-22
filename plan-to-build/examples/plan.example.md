# tagdigest — Plan

Turns `goal.md` into decisions. Basis for `implem-plan.md`.

**Architecture approved:** <date>, by the user (Mockups, Decisions, §1, Tools)

<!-- Example only. It's a small invented project in the shape plan.md should have.
     Don't copy its versions, dates or decisions into a real plan: record what's on
     the user's disk and what the user decided. -->

## Decisions
| Area | Decision | Why |
|---|---|---|
| Language | Python, standard library only | goal req. 6 says no installs beyond Python; nothing here needs a package |
| Entry point | `python3 -m tagdigest <notes-dir>` | Runs from the repo with no install step |
| Tag syntax | `#word` at a word boundary, letters, digits, `-` and `_`; case-folded | goal req. 2; case-folding answers a goal open question ("`#Ideas` and `#ideas` are one tag") |
| Ignored text | Fenced code blocks and inline code | A `#include` in a code sample isn't a tag (goal open question) |
| Output | `INDEX.md` in the notes folder, tags A–Z, notes A–Z under each | goal req. 3; a stable order makes the output testable byte for byte |
| Overwrite | Write to `INDEX.md.tmp`, then rename; never touch any other file | goal req. 5: notes are read-only. A crash can't leave a half-written index |
| Link check | `--check-links` sends one HEAD request per unique external link, 5 s timeout, at most 50 per run | goal req. 7 and its budget; HEAD avoids downloading pages |
| Link check off by default | Without the flag, no network at all | Tests and the verifier stay offline and repeatable |
| Tests | `unittest`, fixtures in `tests/fixtures/notes/` | Standard library only (req. 6) |

## Still open
Nothing blocking.

## Environment on disk
Verified <date> on this machine. A run trusts these over anything remembered.

| Item | Found | How checked |
|---|---|---|
| Claude Code | <version> | `claude --version` |
| Python | <version> | `python3 --version` |
| Sample notes folder | <file count> files, <hash> | `find ~/notes -name '*.md' | wc -l`; `shasum -a 256` of a sorted listing |

## Mockups
tagdigest has no screens; its visible outputs are the index file and the terminal
output, so each mockup is a sample of that text.

| File | Shows | Requirements | SHA-256 |
|---|---|---|---|
| `mockups/INDEX.sample.md` | `INDEX.md` for a small folder: tags A–Z, notes A–Z under each; the "No tags found" case | 2, 3, 4 | <hash> |
| `mockups/check-links.txt` | Terminal output of `--check-links`: progress, then the unreachable links and a summary line | 7 | <hash> |

## 1. Architecture at a glance

```mermaid
flowchart LR
  notes[("notes/*.md")] --> scan --> parse[parse tags and links]
  parse --> build[build index] --> index[INDEX.md]
  parse -- "--check-links" --> check[HEAD each link]
  check -- "🔴 network" --> web((the web))
  check --> report[report section] --> index
```

## Tools
Approved with §1, after the mockups, before the rest of this plan was written.

| Tool | Used for | Version / source | Why | Rejected alternatives | Install |
|---|---|---|---|---|---|
| Python | Runtime for the whole tool | The version in *Environment on disk* | Already on disk; req. 6 allows nothing else | Node.js: an extra install, which req. 6 rules out | On disk |
| `re`, `pathlib`, `os` | Scanning folders, parsing tags and links, the atomic rename | Python standard library | req. 2, 3, 5 | A Markdown parser package: an install, and code spans are simple enough to skip by regex | On disk |
| `urllib.request` | HEAD requests for `--check-links` (🔴) | Python standard library | req. 7 | `requests`: an install (req. 6) | On disk |
| `unittest`, `http.server` | Tests, and a fake HTTP server for the link check | Python standard library | Offline, repeatable tests (req. 6, 7) | `pytest`: an install (req. 6) | On disk |
| cron or launchd | Nightly run | The user's OS | Out of the build's scope; the user schedules it | — | Human-only |

## 2. Parsing
- `scan(root) -> list[Path]`: every `*.md` below `root`, skipping `INDEX.md` and hidden folders.
- `tags(text) -> set[str]`: tags outside code, case-folded.
- `links(text) -> set[str]`: `http`/`https` URLs outside code.

## 3. The index
`build(notes) -> str` returns the whole file. Sample:

```markdown
# Index
## #garden
- [tomatoes](tomatoes.md)
## #ideas
- [app-sketch](projects/app-sketch.md)
```

## Project layout
```
tagdigest/__init__.py   __main__.py   scan.py   index.py   links.py
tests/test_scan.py   test_index.py   test_links.py   fixtures/notes/
scripts/verify.py   check_plan_state.py
```

## Reliability
- A file that isn't valid UTF-8 is skipped and named on stderr; the run still succeeds.
- An empty folder writes an index that says "No tags found".
- Link check: a timeout or 5xx counts as "unreachable"; 401 and 403 count as reachable.

## Milestones
Outline for `implem-plan.md`. One milestone per line; milestone 1 always sets up the
project and builds the verifier.

1. Setup and verifier: package skeleton, test fixtures, `scripts/verify.py` with its own tests.
2. Index: scan, tag parsing, index writing, the CLI.
3. Link check: `--check-links`, with a fake HTTP server in tests and one 🔴 smoke run.

Network or real model calls (🔴 steps): one smoke run of `--check-links` on the sample
folder, at most 50 requests.
Human-only steps: scheduling a nightly run (cron or launchd) is left to the user.

## Risks and unknowns
| Risk | Mitigation |
|---|---|
| Tag rules miss a real-world case | Fixtures include headings, URLs with `#`, code fences and inline code |
| Sites block HEAD requests | 405 is retried once as GET with `Range: bytes=0-0` |
| A large folder makes the run slow | Out of scope for now (goal); the verifier times the fixture run only |
