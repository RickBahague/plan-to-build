# Stage 6 — Result review

**Purpose:** after a run, check the built repo against `goal.md` with eyes that didn't
build it. "Declared complete" has turned out not to be complete before; a fresh
reviewer going requirement by requirement is what catches it. This stage changes no
code: gaps become the next round's work.

**Reads:** `goal.md`, `implem-plan.md`, `REVIEW.md`, `mockups/` if it exists, and the
repo.
**Writes:** `result-review.md`, and the stage's changelog entry if the repo has a
changelog.

## Before you start

- **A fresh session.** Run this after `/clear` or in a new session, not in the session
  that ran the build.
- If `implem-plan.md` still has open tasks (`python3 scripts/check_plan_state.py` fails
  P1), the run isn't finished. Say so, and ask whether to review the partial build
  anyway; recommend resuming the run first.
- If `.goal-running` exists, stop: a run is in progress, or crashed. The user deletes
  it once they know which.

## 1. Run the verifier

Run `<verify cmd>` from `CLAUDE.md` in full and save its output to a file outside the
repo (`mktemp`), so the repo stays as the run left it. Say in one line whether it
ended with the success string. Don't fix anything it reports. The reviewer's read of
that file may ask the user for permission; tell them to allow it.

## 2. Hand off the review

Start the `plan-reviewer` agent with **file paths only**:

> Result review. Documents: `<goal.md>`, `<implem-plan.md>`, `<REVIEW.md>`[,
> mockups: `<mockups/>`].
> Repo: `<repo root>`. Verifier output: `<the saved file>`.

Requirements listed in goal.md's `**Achieved:**` line aren't reviewed one by one: the
full verifier run in step 1 covers them. Pass `goal-archive.md` only if the user asks
for a full audit.

No summary of the build, no opinion of it. If `plan-reviewer` isn't available, follow
the same rule as the readiness stage: in a fresh session, review inline exactly as the
agent's instructions say (requirement by requirement, then every `[!]` and `## Stopped`
entry); otherwise stop and ask the user to install it or `/clear` first.

## 3. Write `result-review.md`

```markdown
# Result review — Round <R>
<date> — <plan-reviewer | inline>. Verifier: <success | RESULT: n FAIL, m PENDING>

| # | Requirement (goal.md) | Met? | Evidence |
|---|---|---|---|
| 1 | <short name> | Yes / Partly / No | <test, file, output> |

Archived: <the numbers in goal.md's **Achieved:** line, or "none">, covered by the verifier run.

## Blocked and Stopped entries
- <ID>: <genuine (cause outside the code) | covers a bug: why>

## Findings
### Blockers
### Should fix
### Nits

## Verdict
<the reviewer's verdict line>
```

Copy the findings as the reviewer wrote them. Check the evidence yourself; mark a
finding that's wrong on the facts as *rejected*, with why, and keep it in the file.

## Checklist (copy into your reply)

- [ ] Fresh session; no `.goal-running`; noted whether the run had finished
- [ ] Ran the full verifier and saved its output outside the repo
- [ ] Handed off to `plan-reviewer` with file paths only (or reviewed inline in a fresh session)
- [ ] `result-review.md` has every goal requirement, each with evidence
- [ ] Every `[!]` and `## Stopped` entry judged genuine or not
- [ ] Changed no code, and no document but `result-review.md` and the changelog entry
- [ ] Logged a changelog entry, if the repo has a changelog, with no "built" after a milestone
- [ ] Named the next step

## Done when

Every requirement has a verdict with evidence. Then name the next step: if anything
is *Partly*, *No*, or a Blocker, "Next: `/plan-to-build round` turns these into the
next round." If everything is met: "Next: `/plan-to-build docs` records the build
as a slide deck." After that the project is done for now; a later `/plan-to-build
round` starts new work.
