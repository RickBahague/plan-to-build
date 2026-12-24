# Stage 7 — Next round

**Purpose:** start round R+1 on a repo whose round R is finished: archive the old
round so the active plan stays short, and write the new round so a fresh run can
carry it out without breaking anything earlier rounds built. Claude reads the
implem-plan at the start of every session, and long plans dilute attention, so only
the active round stays in `implem-plan.md`.

**Reads:** `implem-plan.md`, `goal.md`, `plan.md`, `result-review.md` if it exists,
`REVIEW.md`, `fixes.md` if it exists (the `/bug-to-fix` log, never its archive), the
repo's `scripts/`, and `stages/4-implem-plan.md`, whose rules each part of the new
round follows. **Writes:** `implem-plan.md`, `implem-plan-archive.md`, the changelog's `<base>-archive.md`,
`REVIEW-round<R>.md`, `result-review-round<R>.md`, a fresh `REVIEW.md`, `CLAUDE.md`
(rules that now hold across rounds), `SECTIONS` in `scripts/verify.py`, and updated
script copies in `scripts/`.

## Before you start

- If `.goal-running` exists, stop: a run is in progress or crashed.
- **What's the new round for?** The user's notes (the arguments), the gaps in
  `result-review.md`, or both. If `result-review.md` is missing, recommend
  `/plan-to-build review` first and ask whether to go on without it.
- **New scope goes through goal and plan first.** Fixing gaps against existing
  requirements needs no change to goal.md or plan.md. New requirements or new design
  do: if they aren't in goal.md and plan.md yet, stop and say "Run `/plan-to-build
  interview` (it archives the requirements the last review found met and fills the
  gaps in goal.md), then `plan` (it archives the finished plan sections) and
  `readiness`, then come back to `round`." Never read `goal-archive.md` or
  `plan-archive.md` here. If they are, check readiness saw them: run
  the hash command in SKILL.md (*Changed since review*) and compare it with the
  `**Hashes:**` line of the latest pass in `readiness.md`. On a mismatch, say which
  file changed, recommend `plan` (only goal.md changed) or `readiness`, and ask
  whether to go on.

## 1. Can the scripts read the current plan?

Run `python3 scripts/check_plan_state.py` (and, if an archive exists, add
`--archive implem-plan-archive.md`).

- **P0 or P8 fails:** the plan tracks tasks another way (tables, a progress file,
  checkboxes without bold IDs) or puts two milestones in one section. Convert the
  active round to the task format first: keep every existing ID, carry over done
  (`[x]`) and blocked (`[!]`) states, give each milestone its own `## N. Milestone M —`
  section, and record the conversion under `## Plan deviations` in REVIEW.md. If you
  can't map the old tracking to tasks with confidence, stop and ask the user how. Never
  write a new round on top of a plan the scripts can't read.
- **P1 fails:** tasks are still open, so round R isn't finished. Ask whether to resume
  the run first (recommended) or carry the open tasks into the new round, keeping their
  IDs in the archive and giving them new IDs in the new round.
- Read `Round: R` from §2.

## 2. Archive round R

- Append round R's milestone sections, traceability and human steps to
  `implem-plan-archive.md` under `# Round R` (create the file if it's the first
  archive). Keep task lines exactly as they are, so `--archive` can check that new IDs
  don't collide. A finished round's task lines are all `[x]` or `[!]`.
- If §2 names a changelog, move its entries to `<base>-archive.md` (`CHANGELOG-archive.md`
  for `CHANGELOG.md`), appended under `# Round R`. Keep the file's title and any preamble
  in the changelog, and leave one line in it: `> Entries through round R: <base>-archive.md.`
  Never read the archive here. Entries for round R+1 then go in a short changelog.
- Move `REVIEW.md` to `REVIEW-round<R>.md`, and `result-review.md` to
  `result-review-round<R>.md`, with plain `mv` (never `git mv`: the human stages and
  commits). Old checkpoints and commit messages then can't satisfy this round's checks.
- Create a fresh `REVIEW.md` from `templates/REVIEW.template.md`. If step 1 converted
  the plan, record the conversion under `## Plan deviations` here too, so the new
  round's reviewer sees it.

## 3. Write round R+1 in `implem-plan.md`

Keep §0–§5 and rewrite them for this round, following stage 4 (`stages/4-implem-plan.md`)
for each part:

- §2: `Round: R+1`; the `Changelog:` line unchanged (check the file still exists); no
  `Preflight:` line: rename round R's to `Last preflight:`, the rest unchanged. This
  round's preflight uses it to skip what hasn't changed, then writes its own.
- §1: rule 7's `Round <R> Milestone N built` takes the new round number.
- Milestones numbered from 1 again, one per section, from §6. Task IDs are
  round-prefixed: `R<R+1>.<milestone>.<n>` (`R2.1.3`), so no ID repeats an archived one.
- §0: the new section range, the same verify command and success string, and the guard
  clause: "Keep the verifier at least as strict and every earlier round's checks
  passing."
- §4: the verifier keeps every existing check. This round only adds checks and changes
  `SECTIONS` in `scripts/verify.py` to the new range; never weaken or remove one. A
  task in milestone 1 adds the new checks and their bad-input tests.
- **Recurring fixes become checks.** If `fixes.md` exists, read its entries (never
  `fixes-archive.md`). Where two or more entries touch the same file or component, or
  share a root cause (a class of bug such as unnormalized input or a missing error
  path), propose one verifier check that would have caught them all. Ask the user
  which to adopt (recommended: all). Each adopted check is a §4 row and a milestone 1
  task with bad-input tests, and it names the `BF-<n>` entries it covers.
- Traceability: this round's requirements and gaps → task → test, plus one row per
  adopted fix check (`BF-<n>, …` → task → test). Earlier requirements stay covered by
  the verifier's existing checks; say so in one line.
- Rules that now hold across rounds move to `CLAUDE.md`; long reference material moves
  to separate files, linked by path.

## 4. Update the script copies

Compare the repo's `scripts/check_plan_state.py`, `scripts/snapshot_hashes.py`,
`scripts/stop_hook.py` and `scripts/guard_sentinel.py` (whichever exist) with this
skill's copies (`cmp`). For each that differs, copy the skill's version over it and
record it under `## Plan deviations` in the new REVIEW.md: "Updated
scripts/<name> from the plan-to-build skill." Never update silently. Never touch
`scripts/verify.py` beyond `SECTIONS`: the run filled it in.

## 5. Check

Run `python3 scripts/check_plan_state.py --archive implem-plan-archive.md`. P0, P4 and
P8 must pass and P1 must fail for the open round R+1 tasks. Run `<verify cmd>`: it must
not print the success string.

## Checklist (copy into your reply)

- [ ] No `.goal-running`; the new round's scope is in goal.md and plan.md (or is gap fixes only), and their hashes match the latest readiness pass
- [ ] The scripts read the current plan, or I converted it (IDs and states kept, deviation recorded) or asked
- [ ] Round R archived: plan sections in `implem-plan-archive.md`, `REVIEW-round<R>.md`, `result-review-round<R>.md`
- [ ] If §2 names a changelog: round R's entries are under `# Round R` in `<base>-archive.md`, and the changelog keeps its title and the pointer line
- [ ] A fresh REVIEW.md from the template
- [ ] `Round: R+1`; milestones from 1; IDs `R<R+1>.<m>.<n>`; same `Changelog:` line; no `Preflight:` line (renamed to `Last preflight:`)
- [ ] §0 keeps every earlier round's checks passing; the verifier only gains checks and a new `SECTIONS`
- [ ] If `fixes.md` exists: proposed a verifier check for each group of recurring fixes, and added the ones the user adopted to §4, milestone 1 and traceability
- [ ] Script copies compared; any update recorded under *Plan deviations*
- [ ] `check_plan_state.py --archive implem-plan-archive.md`: P0, P4, P8 pass; P1 fails
- [ ] Logged a changelog entry, if the repo has a changelog, with no "built" after a milestone
- [ ] Proposed a commit message; named the next stage: `/plan-to-build preflight`

## Done when

`implem-plan.md` holds only round R+1, round R is archived and still checkable, and a
fresh run of the new §0 line would keep every earlier check passing. Then: "Next:
`/plan-to-build preflight`."
