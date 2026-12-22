# tagdigest — Implementation Plan (runnable via `/goal`)
Derived from `plan.md` (§N refers there). Project commands and reminders: CLAUDE.md.

<!-- Example only: the same invented project as goal.example.md and plan.example.md,
     as the implem-plan stage would write it before a run (every task open). A test
     runs check_plan_state.py on it. Don't copy its commands or budget into a real plan. -->

## 0. How to run it
Run model: `sonnet`. In either mode, start the run in a new process:
`claude --model sonnet`.

With `/goal` (checked in preflight), paste this line:

/goal Every task line in implem-plan.md §6–§8 is marked [x], or [!] with a matching
entry under "Blocked" in REVIEW.md; and the last output of `python3 scripts/verify.py`
in this session ends with "TAGDIGEST: VERIFIED"; or REVIEW.md has a "## Stopped"
section naming the failing check and why only the human can fix it. First create
`.goal-running`; delete it when done. Keep the verifier at least as strict and every
earlier round's checks passing. Propose commit messages; the human commits.

Without `/goal`, preflight installs `scripts/stop_hook.py` and `scripts/guard_sentinel.py`
as hooks. Then start a new `claude` process and send this prompt instead:

Create `.goal-running` if it doesn't exist, then work until: every task line in
implem-plan.md §6–§8 is marked [x], or [!] with a matching entry under "Blocked" in
REVIEW.md, and the last output of `python3 scripts/verify.py` ends with
"TAGDIGEST: VERIFIED"; or REVIEW.md has a "## Stopped" section naming the failing check
and why only the human can fix it. Don't delete `.goal-running`: the Stop hook removes
it when the check passes. Keep the verifier at least as strict and every earlier
round's checks passing. Propose commit messages; the human commits.

## 1. Rules for this run
Every rule, with its reason. CLAUDE.md repeats the ones that hold in every round as
short reminders; where the two differ, this table wins.

| # | Rule | Why |
|---|---|---|
| 1 | Take the first unchecked task, finish it, test it, tick it. Skip only a task whose Verify already passes. | Order encodes dependencies; ticks are the resume point |
| 2 | Write the task's tests first and run them to see them fail, then implement. | A test that has never failed proves nothing |
| 3 | A task is done when its tests exist and pass, plus the full suite. Fix the code, not the test. | Weakened tests hide regressions |
| 4 | Keep the verifier at least as strict. If a check is genuinely wrong, fix it and explain in REVIEW.md. | The verifier is the only definition of done |
| 5 | Run code only with `python3`, standard library only. Add no dependencies. | goal req. 6: no installs |
| 6 | Propose a commit message per milestone in REVIEW.md, under `### Milestone N`. The human commits. | Everything is reviewed before it enters history |
| 7 | Add one changelog entry per milestone in `CHANGELOG.md`'s existing style (learn it from the last 20 lines, not the whole file), with `Round 1 Milestone N built` in its first line. | Only a run writes "built", so planning entries can't count |
| 8 | At a milestone's checkpoint, write what to review under `## Checkpoint N` in REVIEW.md and keep going. | Unattended runs shouldn't wait |
| 9 | Mark a task `[!]` only for causes outside the code, with a Blocked entry: the reason, what you tried, what the human should do. Fix bugs. The same applies to `## Stopped`. | "Blocked" can't hide bugs |
| 10 | Use the network only in T3.3, within the §3 budget. Tests use the fake server. | Cost, rate limits, a repeatable test suite |
| 11 | Leave the steps in §10 to the human. | They need the user's own machine and judgment |
| 12 | Treat goal.md, plan.md and `mockups/` as read-only; record deviations under `## Plan deviations`. | The user's intent stays authoritative |
| 13 | Finish by running `python3 scripts/verify.py` and showing its full output. | Proof in this session, not a claim |
| 14 | Read only what the next task needs: at session start, §0–§5 and the active milestone, `git status --short`, the changelog's entries for round 1 (`grep -n 'Round 1 ' CHANGELOG.md`, then its last 20 lines) and REVIEW.md's `## Plan deviations`; for a task, the files it names and the plan § it cites. Don't read archives (`*-archive.md`, `*-round*.md`), `evidence/`, logs or `readiness.md` unless the user asks: the verifier enforces earlier rounds. | Every line read costs attention for the rest of the session |

## 2. Scope
| In scope for `/goal` | Human only |
|---|---|
| The `tagdigest` package, its tests, `scripts/verify.py`, the fixture notes | Scheduling a nightly run; running it on the real notes folder; commits |

Round: 1
Changelog: CHANGELOG.md

## 3. Live-call budget
| 🔴 task | Calls | Limit |
|---|---|---|
| T3.3 | HEAD requests to the links in `tests/fixtures/notes/` | 50 requests, one run |

## 4. Definition of done
`python3 scripts/verify.py` prints one line per check and ends with
"TAGDIGEST: VERIFIED" only when all pass.

| ID | Check | Added in |
|---|---|---|
| V1 | Plan state (`scripts/check_plan_state.py`) | skeleton |
| V2 | Tests pass, network off (`python3 -m unittest discover tests`) | T1.3 |
| V3 | End to end: the fixture folder gives `tests/fixtures/INDEX.expected.md` byte for byte, and no fixture note changes | T2.3 |
| V4 | Traceability: every requirement in §9 names a test that exists | T2.3 |

## 5. Test strategy
- `unittest` only. Every test works in a temporary copy of `tests/fixtures/notes/`.
- No network in tests: link checks run against a local `http.server` fake on a free port.
- The 🔴 smoke run (T3.3) isn't a test; its output goes to REVIEW.md.

## 6. Milestone 1 — Setup and verifier
- [ ] **T1.1 Package skeleton** (`tagdigest/__init__.py`, `tagdigest/__main__.py`) — plan §1
  - `python3 -m tagdigest <folder>` parses its arguments and exits 0
  - Tests: `tests/test_cli.py` — help text, a missing folder exits 2
  - Verify: `python3 -m unittest tests.test_cli`
- [ ] **T1.2 Fixture notes** (`tests/fixtures/notes/`) — plan §2
  - Notes with headings, URLs containing `#`, fenced code, inline code, a non-UTF-8 file, a hidden folder
  - Tests: `tests/test_fixtures.py` — the fixture set has each case
  - Verify: `python3 -m unittest tests.test_fixtures`
- [ ] **T1.3 Verifier** (`scripts/verify.py`, `tests/test_verify.py`) — plan §1
  - Fill in V2; V3 and V4 stay PENDING until T2.3
  - Tests: `tests/test_verify.py` — each bad input (no task lines, malformed task line,
    unticked task, unmatched [!], ## Stopped, failing check, PENDING check, missing or
    planning-only changelog entry, missing checkpoint or commit message) makes it fail
    and leaves out the success string
  - Verify: `python3 -m unittest tests.test_verify`
**Checkpoint 1** → REVIEW.md: current verifier output, and the test_verify results showing it fails on each bad input

## 7. Milestone 2 — Index
- [ ] **T2.1 Scan and parse** (`tagdigest/scan.py`) — plan §2
  - `scan`, `tags`, `links` as plan §2 defines them
  - Tests: `tests/test_scan.py` — goal req. 1, 2 and 4: hidden folders, code, case-folding, bad UTF-8
  - Verify: `python3 -m unittest tests.test_scan`
- [ ] **T2.2 Build the index** (`tagdigest/index.py`) — plan §3
  - `build(notes) -> str`; atomic write via `INDEX.md.tmp`
  - Tests: `tests/test_index.py` — order, relative links, empty folder, no other file touched
  - Verify: `python3 -m unittest tests.test_index`
- [ ] **T2.3 End to end** (`tagdigest/__main__.py`, `tests/fixtures/INDEX.expected.md`, `scripts/verify.py`) — plan §3
  - Wire the CLI to scan and build; add V3 and V4
  - Tests: `tests/test_e2e.py` — the fixture folder gives the expected index
  - Verify: `python3 scripts/verify.py --only V3,V4`
**Checkpoint 2** → REVIEW.md: the generated index for the fixture folder

## 8. Milestone 3 — Link check
- [ ] **T3.1 Link checker** (`tagdigest/links.py`) — plan *Reliability*
  - HEAD with a 5 s timeout; 405 retried once as GET with `Range: bytes=0-0`; 401/403 reachable
  - Tests: `tests/test_links.py` — against the fake server: each status, timeout, the 50-link cap
  - Verify: `python3 -m unittest tests.test_links`
- [ ] **T3.2 `--check-links` report** (`tagdigest/__main__.py`, `tagdigest/index.py`) — plan §1
  - An *Unreachable links* section in `INDEX.md`; no network without the flag
  - Tests: `tests/test_e2e.py` — the flag adds the section; without it no socket opens
  - Verify: `python3 -m unittest tests.test_e2e`
- [ ] **T3.3 Smoke run** 🔴 (`REVIEW.md`) — plan *Milestones*
  - Run `python3 -m tagdigest --check-links tests/fixtures/notes` once; paste the report
    under `## Checkpoint 3` in REVIEW.md, then tick this task
  - Verify: `python3 scripts/verify.py --only V1` (P7 needs the checkpoint's content)
**Checkpoint 3** → REVIEW.md: the smoke run's report

## 9. Traceability
| Requirement (goal.md) | Task | Test |
|---|---|---|
| 1 Every note | T2.1 | `tests/test_scan.py` |
| 2 Tag syntax | T2.1 | `tests/test_scan.py` |
| 3 Index | T2.2, T2.3 | `tests/test_index.py`, `tests/test_e2e.py` |
| 4 Bad input | T2.1, T2.2 | `tests/test_scan.py`, `tests/test_index.py` |
| 5 Read-only notes | T2.2, T2.3 | `tests/test_index.py`, V3 |
| 6 No installs | T1.1 | V2 (standard library only) |
| 7 Link check | T3.1, T3.2 | `tests/test_links.py`, `tests/test_e2e.py` |

## 10. Human steps after /goal
1. Read REVIEW.md: every `[!]` and `## Stopped` entry must have a cause outside the code.
2. Run `python3 scripts/verify.py` yourself.
3. Review the diff milestone by milestone and commit with the proposed messages.
4. Run `python3 -m tagdigest ~/notes` on the real folder and read the index.
5. If you want it nightly, add a cron or launchd entry yourself.
