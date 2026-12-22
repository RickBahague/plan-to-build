# <Project> — Implementation Plan (runnable via `/goal`)
Derived from `plan.md` (§N refers there). Project commands and reminders: CLAUDE.md.

## 0. How to run it
Run model: `<run model>`. In either mode, start the run in a new process:
`claude --model <run model>`.

With `/goal` (checked in preflight), paste this line:

/goal Every task line in implem-plan.md §6–§<K> is marked [x], or [!] with a matching
entry under "Blocked" in REVIEW.md; and the last output of `<verify cmd>` in this
session ends with "<SUCCESS STRING>"; or REVIEW.md has a "## Stopped" section naming
the failing check and why only the human can fix it. First create `.goal-running`;
delete it when done. Keep the verifier at least as strict and every earlier
round's checks passing. Propose commit messages; the human commits.

Without `/goal`, preflight installs `scripts/stop_hook.py` and `scripts/guard_sentinel.py`
as hooks. Then start a new `claude` process and send this prompt instead:

Create `.goal-running` if it doesn't exist, then work until: every task line in
implem-plan.md §6–§<K> is marked [x], or [!] with a matching entry under "Blocked" in
REVIEW.md, and the last output of `<verify cmd>` ends with "<SUCCESS STRING>"; or
REVIEW.md has a "## Stopped" section naming the failing check and why only the human
can fix it. Don't delete `.goal-running`: the Stop hook removes it when the check
passes. Keep the verifier at least as strict and every earlier
round's checks passing. Propose commit messages; the human commits.

## 1. Rules for this run
Every rule, with its reason. CLAUDE.md repeats the ones that hold in every round as
short reminders; where the two differ, this table wins.

| # | Rule | Why |
|---|---|---|
| 1 | Take the first unchecked task, finish it, test it, tick it. Skip only a task whose Verify already passes. | Order encodes dependencies; ticks are the resume point |
| 2 | Write the task's tests first and run them to see them fail, then implement. | A test that has never failed proves nothing |
| 3 | A task is done when its tests exist and pass, plus lint and the full suite. Fix the code, not the test. | Weakened tests hide regressions |
| 4 | Keep the verifier at least as strict. If a check is genuinely wrong, fix it and explain in REVIEW.md. | The verifier is the only definition of done |
| 5 | Run code only through `<run cmd>`. Add dependencies with `<add-dep cmd>`. | Builds stay reproducible; the system stays clean |
| 6 | Propose a commit message per milestone in REVIEW.md, under `### Milestone N`. The human commits. | Everything is reviewed before it enters history |
| 7 | If §2 names a changelog, add one entry per milestone in the file's existing style (learn it from the file's last 20 lines, not the whole file), with `Round <R> Milestone N built` in its first line. If §2 says `Changelog: none`, don't create one. | Only a run writes "built", so planning entries can't count as a milestone's entry |
| 8 | At a milestone's checkpoint, write what to review under `## Checkpoint N` in REVIEW.md and keep going. | Unattended runs shouldn't wait |
| 9 | Mark a task `[!]` only for causes outside the code, with a Blocked entry: the reason, what you tried, what the human should do. Fix bugs. The same applies to `## Stopped`. | "Blocked" can't hide bugs |
| 10 | Use the network or real model calls only in 🔴 tasks, within the §3 budget. | Cost, rate limits, a repeatable test suite |
| 11 | Leave human-only actions to §<K+2>. | They need judgment, credentials or OS permission |
| 12 | Treat goal.md, plan.md and `mockups/` as read-only; record deviations under `## Plan deviations`. | The user's intent stays authoritative |
| 13 | Finish by running `<verify cmd>` and showing its full output. | Proof in this session, not a claim |
| 14 | Read only what the next task needs: at session start, §0–§5 and the active milestone, `git status --short`, the changelog's entries for this round (`grep -n 'Round <R> '` on it, then its last 20 lines) and REVIEW.md's `## Plan deviations`; for a task, the files it names and the plan § it cites. Don't read archives (`*-archive.md`, `*-round*.md`), `evidence/`, logs or `readiness.md` unless the user asks: the verifier enforces earlier rounds. | Every line read costs attention for the rest of the session |

## 2. Scope
| In scope for `/goal` | Human only |
|---|---|
| <what the run builds> | <sudo, credentials, OS permissions, deploys, commits> |

Round: 1
Changelog: <CHANGELOG.md | CHANGES.md | bugs.md | none>

## 3. Live-call budget
| 🔴 task | Calls | Limit |
|---|---|---|
| <task ID> | <what it calls> | <number of calls or cost> |

## 4. Definition of done
`<verify cmd>` prints one line per check and ends with "<SUCCESS STRING>" only when all pass.

| ID | Check | Added in |
|---|---|---|
| V1 | Plan state (`scripts/check_plan_state.py`) | skeleton |
| V2 | Tests pass | T1.<n> |
| V3 | <lint, substance, end to end, …> | T<m>.<n> |

## 5. Test strategy
<layers, offline by default, fakes for outside services, how 🔴 tests are excluded>

## 6. Milestone 1 — Setup and verifier
- [ ] **T1.1 <Skeleton>** (`<files>`) — plan §<N>
  - <what to build>
  - Tests: `<test file>` — <cases>
  - Verify: `<test cmd> <test file>`
- [ ] **T1.<n> Verifier** (`scripts/verify.py`, `tests/test_verify.py`) — plan §<N>
  - Fill in `scripts/verify.py`: V2 and every check in §4 that exists by now. Its first
    check runs the repo's own `scripts/check_plan_state.py`, never the skill's.
  - Tests: `tests/test_verify.py` — each bad input (no task lines, malformed task line,
    unticked task, unmatched [!], ## Stopped, failing check, PENDING check, missing or
    planning-only changelog entry, missing checkpoint or commit message) makes it fail
    and leaves out the success string
  - Verify: `<test cmd> tests/test_verify.py`
**Checkpoint 1** → REVIEW.md: current verifier output, and the test_verify results showing it fails on each bad input

## 7. Milestone 2 — <title>
- [ ] **T2.1 <name>** (`<files>`) — plan §<N>
  - Tests: `<test file>` — <cases>
  - Verify: `<test cmd> <test file>`
**Checkpoint 2** → REVIEW.md: <what the human should look at>

## <K+1>. Traceability
| Requirement (goal.md) | Task | Test |
|---|---|---|
| 1 | T<m>.<n> | `<test>` |

## <K+2>. Human steps after /goal
1. Read REVIEW.md: every `[!]` and `## Stopped` entry must have a cause outside the code.
2. Run `<verify cmd>` yourself.
3. Review the diff milestone by milestone and commit with the proposed messages.
4. <installs, credentials, OS permissions, deploys>
