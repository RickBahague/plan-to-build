# Stage 5 — Preflight, and handing over the run

**Purpose:** prove, before the run, that everything the run depends on works as
written: the exact commands, the verifier skeleton, the changelog, and either `/goal`
or the Stop-hook fallback. Then hand the user what they need to start the run, which
isn't a stage of this skill.

**Reads:** implem-plan §0–§5 and every task's Verify line, `CLAUDE.md`, the repo's
`scripts/`. **Writes:** in the real repo, `.claude/settings.local.json` and, in
fallback mode, `scripts/stop_hook.py` and `scripts/guard_sentinel.py`; a sibling
snapshot if the plan reads sibling repos; `.gitignore` lines (steps 4 and 6);
fixes to a command in `implem-plan.md` or `CLAUDE.md` that fails (step 1); and the
`Preflight:` line in implem-plan §2 (step 9).
Everything else happens in a scratch copy. The report goes in your reply.

## Two repos, always named

- **Real repo** (R): the current folder, where the run will happen. Settings, hooks
  and the sibling snapshot go here, because the run needs them here.
- **Scratch copy** (S): a throwaway copy for the dry run, so nothing the commands do
  touches R. Make it, from R's root, in one command:
  ```bash
  test -f implem-plan.md && R=$(pwd -P) && S=$(mktemp -d)/repo && rsync -a --exclude .goal-running "$R/" "$S/" && echo "R=$R S=$S"
  ```
  Delete it at the end.

**Shell variables don't last between Bash calls.** After that command, write R's and
S's literal paths into every later command; never `$R` or `$S`. An unset `R` makes
rsync copy the whole disk, and an empty `CLAUDE_PROJECT_DIR` makes the hooks test R
instead of S.

Every line of the report says which of the two a step ran in. Hooks installed in S
would vanish with it.

## Before you start

- `implem-plan.md`, `CLAUDE.md`, `scripts/verify.py` and `scripts/check_plan_state.py`
  must exist in R. If not: "Run `/plan-to-build implem` first."
- If `.goal-running` exists in R, a run is in progress or crashed. Stop and tell the
  user to find out which, and delete it themselves if the run is over.
- If the latest pass in `readiness.md` doesn't list `implem-plan` among its documents,
  the implem-plan hasn't had its cold review. Recommend `/plan-to-build readiness`
  first, and ask whether to go on without it.
- **Changed since review?** Run the hash command in SKILL.md (*Changed since review*)
  and compare it with the `**Hashes:**` line of the latest pass in `readiness.md`. On a
  mismatch, say which file changed, recommend `plan` (only goal.md changed) or
  `readiness`, and ask whether to go on.

## Later preflights: what can be skipped

implem-plan §2 may hold a `Last preflight:` line: the record of the last preflight that
passed, kept when the plan changed. Compare it with today:

| Step | Skip | Only if |
|---|---|---|
| 5. Asking about `/goal` | The question; use the recorded mode | The line's Claude Code version equals `claude --version` |
| 7. Trying the hooks | The whole step | The recorded mode is fallback, and the line's `hooks` hash equals the one from step 7's command, run after step 6 |
| Telling the user how to start | The parts that haven't changed (see there) | The question was skipped, so the mode is the same |

Everything else runs every round, because it depends on the repo as it is now. If there
is no such line, a value is missing from it, or the user's notes say `full`, skip
nothing. Name each skipped step in the report, with the matching value.

## Steps

From round 2 on, do step 2 before step 1: the verifier already runs some of the commands.

1. **Dry-run the commands (S).** Collect every command the run will use: the verify,
   test, lint, run and add-dependency commands in `CLAUDE.md` and implem-plan §1, every
   task's Verify command, and any command a rule gives to agents or scripts. Run each
   distinct command once, exactly as written, from S's root, with a time limit, except
   for three kinds:
   - a command that a check in `scripts/verify.py` runs with identical arguments, if that
     check passed in step 2: it's proven, so report it as "OK (V<n>)". If the arguments
     differ at all, or the check didn't pass, run it;
   - an add-dependency command: check that the tool exists (`<tool> --version`); don't
     add anything;
   - a 🔴 command (network or real model calls, see implem-plan §3): check only that
     its tool exists. Never run it: that would spend the run's budget, which rule 10
     doesn't allow outside the run.

   Classify each:
   - **OK**: it ran.
   - **Not built yet**: expected before anything is built. The tool ran and failed only
     because the task's files don't exist yet (the test runner can't find the test
     module; `verify.py --only V3` exits 2 because V3 isn't written yet). Or the tool
     is missing, but a task installs it (`uv add --dev pytest` in T1.1) and the
     installer itself exists. Name the task in the report.
   - **FAIL**: a missing tool that no task installs, a wrong flag, a syntax error, a
     crash, a wrong path. Fix the command in R's `implem-plan.md` or `CLAUDE.md` (the
     command, not the tool), say what you changed, and re-run in S.
2. **Run the verifier (S).** `<verify cmd>` must exit non-zero and end with
   `RESULT:`, with V1 failing on P1. The success string must not appear. Run
   `python3 scripts/check_plan_state.py`: P0 and P8 pass, P1 fails.
   - **Round 1:** the verifier is the skeleton, so V2 is PENDING. Phase-gated mode:
     `<verify cmd> --through 1` must also fail, without the phase string.
   - **Round 2 and later:** add `--archive implem-plan-archive.md` to the
     `check_plan_state.py` command; P4 must pass too (no task ID repeats an archived one).
     In the verifier's output, **every check except V1 must PASS**: they are the earlier
     rounds' checks, and the run must not start on a regression. If one fails, run
     `<verify cmd> --only <ID>` in R. If it passes there, the scratch copy caused it
     (an absolute path, for example): say so. If it fails there too, it's a FAIL: the
     user fixes it before the run, or, if a task in this round is meant to fix it, name
     the task and ask whether to go on. Phase-gated mode: to run the suite only once, use
     `<verify cmd> --through 1` as the full run and `<verify cmd> --only V1` for the
     whole range; neither may print the success string or the phase string.
3. **Changelog (R).** If §2 names a file, it must exist at R's root. If it doesn't, the
   user creates it (or runs `/log-change`) or changes §2 to `Changelog: none`. Never
   create it.
4. **Sibling repos (R).** If the plan reads sibling repos, run
   `python3 scripts/snapshot_hashes.py snapshot <dir>...` in R, then `check`, which must
   print `SIBLINGS: UNCHANGED`. If R uses git, make sure `.sibling-hashes.json` is in
   `.gitignore` (it holds absolute paths); add the line if it's missing, and say so.
5. **`/goal` or the fallback.** Unless the table above lets you skip it, ask the user:
   "Type `/` in Claude Code and look for `/goal`. Is it listed?" Recommend checking with the Claude Code they'll run with. Also
   run `claude --version` and compare it with *Environment on disk* in plan.md; report a
   difference. `/goal` must keep going task after task, stop only on the condition seen
   in the session, and resume from the files given the same line. If it's missing, or
   the user knows it doesn't behave like that, use the fallback.
6. **Settings (R).** Merge into R's `.claude/settings.local.json` (this machine only),
   keeping everything already there. Read it first, and write only what's missing or
   different. Use the `update-config` skill if it's available.
   If R uses git, make sure `.claude/settings.local.json` is in `.gitignore`; add the
   line if it's missing, and say so. Always:
   ```json
   { "env": { "BASH_DEFAULT_TIMEOUT_MS": "600000" } }
   ```
   so Claude's Bash tool waits for the whole verifier (its default is 120 s; the
   verifier's budget is capped at 540 s). Never add a `model` setting: it would apply to
   every session in R, planning and reviews included. The run model goes on the
   command line (§0).
   **Fallback only:** copy `scripts/stop_hook.py` and `scripts/guard_sentinel.py` from this
   skill into R's `scripts/`, and add:
   ```json
   {
     "hooks": {
       "Stop": [{ "hooks": [{ "type": "command", "timeout": 660,
         "command": "python3 \"$CLAUDE_PROJECT_DIR/scripts/stop_hook.py\" --verify \"<verify cmd>\" --hook-timeout 660" }] }],
       "PreToolUse": [{ "matcher": "Bash|Edit|Write|MultiEdit|NotebookEdit",
         "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/scripts/guard_sentinel.py\"" }] }]
     }
   }
   ```
   The numbers are for the 540 s cap, not the current `TOTAL_TIMEOUT`, so raising it
   later needs no change here. **Phase-gated mode:** `--verify` carries the phase,
   `"<verify cmd> --through <N>"`, with N the phase about to run. Each later phase
   changes that one number (step 4 of starting the run).
   **`/goal` mode:** don't install the hooks: there, Claude deletes the sentinel itself,
   and the guard would stop it. If R's settings already hold `stop_hook.py` or
   `guard_sentinel.py` entries from an earlier fallback run, remove those two entries,
   keep the scripts, and say so.
7. **Try the hooks (fallback only).** First get the hooks hash, in R. It covers the
   registered hooks (with the verify command), both scripts, and the constants the Stop
   hook reads from `verify.py`:
   ```bash
   python3 -c 'import hashlib,json; b=json.dumps(json.load(open(".claude/settings.local.json")).get("hooks",{}),sort_keys=True); b+="".join(open("scripts/"+f).read() for f in ("stop_hook.py","guard_sentinel.py")); b+="".join(l for l in open("scripts/verify.py") if l.startswith(("SUCCESS","TOTAL_TIMEOUT"))); print(hashlib.sha256(b.encode()).hexdigest()[:12])'
   ```
   If the table above lets you skip the trial, go to step 8. Otherwise copy both
   hook scripts into S's `scripts/` too, then,
   with R's and S's literal paths in place of `<R>` and `<S>`:
   - in R, with no `.goal-running`: run the Stop hook command with
     `CLAUDE_PROJECT_DIR=<R>`. It must exit 0 at once;
   - in S: create `<S>/.goal-running`, run the Stop hook with `CLAUDE_PROJECT_DIR=<S>`.
     It must exit 2 and print the verifier's FAIL lines and "Continue with the first
     unchecked task", and `<S>/.goal-running` must now hold `1`;
   - in S, with `.goal-running` present: pipe
     `{"tool_name":"Bash","tool_input":{"command":"rm .goal-running"},"cwd":"<S>"}` to
     `guard_sentinel.py` with `CLAUDE_PROJECT_DIR=<S>`. It must exit 2.

   Check that R still has no `.goal-running`: if it has, a variable was empty, so the
   test ran in the wrong repo.
8. **Clean up.** Delete S. Check that R has no `.goal-running`.
9. **Record it (R).** Only if nothing still fails, write this line in implem-plan §2,
   directly under `Changelog:`, replacing any earlier one:
   `Preflight: Round <R>, <date>, <`/goal` | fallback> mode, Claude Code <version>`, and
   in fallback mode `, hooks <hash>` after it. Delete any `Last preflight:` line.
   `/plan-to-build status` reads the new one: the settings from step 6 outlast a round, so they can't show that this
   round had its preflight. If something still fails, there must be no `Preflight:` line:
   rename an earlier one to `Last preflight:`.

## The report

A table: step | repo (R or S) | command | result (OK, not built yet, FAIL, fixed, skipped). Then
the mode (`/goal` or fallback), the run model from §0, what was written to R, and
anything the user must fix before the run. If anything still fails, say the run isn't ready and stop there.

## Then tell the user how to start the run

The run follows implem-plan.md and `CLAUDE.md`, not this skill. Give the user these
steps, filled in for their mode. If the `/goal` question was skipped,
give only the command from §0, the line or prompt to paste, any new commands to allow
under *Permissions*, and what changed since the last run; offer the full steps.

1. **Permissions.** Allow the project's routine commands (`/permissions`, or
   `/fewer-permission-prompts` after a supervised session), so the run doesn't stall.
   Keep `git commit`, `git push`, sudo and deploys off the allowlist. Skip-all-permission
   modes belong only in a container or VM with no network.
2. **A fresh process, with the run model.** Quit and start a new process in R with
   the command in §0, `claude --model <run model>`, in both modes: settings such as
   the Bash timeout and the hooks may load only when a session starts, and `/clear`
   doesn't start one. Fallback: check that `/hooks` lists the Stop hook and the guard.
3. **Start.** Paste the `/goal` line from implem-plan §0, or in fallback mode the prompt
   below it.
4. **Watch the first tasks.** If you correct the same thing twice, press Esc, `/clear`,
   and paste a sharper line instead of piling on corrections. If the run model fails
   the same task again and again, resume with a stronger one (`claude --model opus`),
   and consider changing the run model in §0 for the next round. To resume later,
   paste the same line in a new session: the state is in the files. In fallback mode, delete
   `.goal-running` (or write `0` into it) yourself first; the guard stops Claude from
   touching it.
5. **Phase-gated mode.** The run stops when the phase string appears. Review the
   milestone (its checkpoint in REVIEW.md), then change N to N+1 in the §0 line. In
   fallback mode, also change `--through <N>` in the Stop hook's command in
   `.claude/settings.local.json`. Then start the next phase as in steps 2–3. The last
   phase uses the full line, and in fallback mode a hook command without `--through`, so
   the run ends with the bare success string.

How the run ends:

| You see | Means | Do |
|---|---|---|
| The success string, from a full verifier run | Done | Read REVIEW.md, re-run the verifier, commit per milestone, do the human steps, then `/plan-to-build review` in a fresh session |
| `<SUCCESS> — PHASE N` (phase-gated) | Milestones 1..N are done | Review milestone N, commit it, then start phase N+1 (step 5) |
| `## Stopped` in REVIEW.md | The verifier can't pass for a cause outside the code | Check it really isn't a bug, fix the cause, resume |
| `RUN CAP REACHED` (fallback) | The hook sent Claude back more than 3 × the task count (at least 40) | Read the verifier output and REVIEW.md, reset `.goal-running`, resume |
| `TIMEOUT MISMATCH` (fallback) | The hook was registered with a shorter timeout | Re-run preflight, start a new `claude` process, resume |
| A leftover `.goal-running` | The run didn't finish cleanly | Delete it, then find out why |

After a fallback run the hooks can stay registered: without `.goal-running` they let
every stop through at once. A later preflight in `/goal` mode removes them (step 6).

Every `[!]` and `## Stopped` entry needs a cause outside the code. Nothing checks this
but the user; an entry that covers a bug means the run failed.

## Checklist (copy into your reply)

- [ ] goal.md and plan.md match the hashes in the latest readiness pass (or the user chose to go on)
- [ ] Made the scratch copy S with the one-line command; later commands use R's and S's literal paths
- [ ] If §2 has a `Last preflight:` line: compared it with today; skipped only what the table allows, and reported each skip
- [ ] Dry-ran every distinct command as written in S (🔴 and add-dependency commands: tool checked, not run; commands a passing check ran: not repeated); fixed and re-ran any FAIL
- [ ] The verifier fails with `RESULT:` and no success string; P0 and P8 pass, P1 fails
- [ ] Round 2 and later: every check except V1 passes; P4 passes with `--archive`
- [ ] The changelog named in §2 exists in R (or §2 says `none`)
- [ ] Sibling snapshot taken in R and `.sibling-hashes.json` ignored (if siblings are read)
- [ ] Asked the user whether `/goal` is listed (or skipped it); compared `claude --version` with plan.md
- [ ] Merged `BASH_DEFAULT_TIMEOUT_MS` into R's `.claude/settings.local.json`, kept out of git
- [ ] Fallback only: copied and registered both hooks in R, and tried them (R exit 0, S exit 2, guard exit 2; still no sentinel in R) or skipped the trial on a matching hash
- [ ] `/goal` mode: no plan-to-build hooks left in R's settings
- [ ] Deleted S; no `.goal-running` in R
- [ ] Nothing still fails: wrote `Preflight: Round <R>, …` under `Changelog:` in implem-plan §2 with the Claude Code version (and hooks hash in fallback mode) (otherwise there is no such line)
- [ ] Reported, then gave the user the steps to start the run, for their mode, with the run model's command
- [ ] Logged a changelog entry, if the repo has a changelog, with no "built" after a milestone

## Done when

Every command ran as written, the verifier fails only as it should, and the run's mode is
set up in the real repo. Then: "Next: set permissions, then start a new `claude`
process and the run as above. After it: `/plan-to-build review` in a fresh session."
