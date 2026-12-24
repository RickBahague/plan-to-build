# Workflow: using the `plan-to-build` skill

This is your side of the method: what you type, where, and what to check before moving
on. The method itself is in the skill's own files (`plan-to-build/`); this page links
to them.

---

## At a glance

| # | Step | You type | Where | Model | Claude writes | Before moving on, check |
|---|---|---|---|---|---|---|---|
| 1 | Interview | `/plan-to-build interview <idea>` | Any session | Opus | `goal.md` (and `goal-archive.md` from round 2) | Requirements are numbered and testable; no open question without an `[ANSWER]` |
| 2 | Plan | `/plan-to-build plan` | Same session or fresh | Opus | `plan.md`, `mockups/` (and `plan-archive.md` from round 2) | You approved the mockups, then §1 (a Mermaid architecture diagram) and the *Tools* table; decisions have a *Why*; *Environment on disk* includes `claude --version`; "Still open: nothing blocking" |
| 3 | Readiness | `/plan-to-build readiness` | Any session; the review runs in the `plan-reviewer` subagent | Opus (the reviewer is pinned to Opus) | `readiness.md`, fixes to goal/plan | No blockers left. Repeat the step if there were any (2–3 passes is normal) |
| 4 | Implem-plan | `/plan-to-build implem`, then `/plan-to-build readiness` again | Normal mode; readiness in a fresh session | Opus | `implem-plan.md`, `CLAUDE.md`, `REVIEW.md`, `scripts/`; a readiness pass on them | §0 names the run model and has the `/goal` line and the fallback prompt; §2 has `Round:` and `Changelog:`; every task names files, a plan § and a Verify command; the readiness pass lists implem-plan |
| 5 | Preflight | `/plan-to-build preflight` | Dry run in a scratch copy; fallback hooks in the real repo | Opus | A report | Commands run as written; `/goal` is available (or the fallback hooks are set up in the real repo); the verifier fails only on open work |
| 6 | Permissions | `/permissions` or `/fewer-permission-prompts` | The repo | — | Settings | Routine commands allowed; `git commit`/`push`, sudo and deploys are not |
| 7 | Run | `claude --model <run model>`, then paste the §0 line | The repo, fresh session | The run model in §0 (default Sonnet) | Code, tests, `REVIEW.md`, changelog entries | The verifier's success string appears in the session |
| 8 | Hand-off and review | Your checks, then `/clear` and `/plan-to-build review` | You; then a fresh session, the review in `plan-reviewer` | Opus (reviewer pinned) | `result-review.md` | Everything in [After the run](#8-after-the-run); every requirement has a verdict |
| 9 | Next round | `/plan-to-build round` | Normal mode | Opus | New round in `implem-plan.md`, archives, checks from recurring fixes | Same checks as step 4; then preflight again |
| 10 | Docs (all met only) | `/plan-to-build docs` | Any session, after a review with every requirement met | Opus | `docs/architecture.mmd`, `.svg`, `slides.md`, `slides.pptx` | Every slide's facts trace to a file; the diagram matches the build |

**Models.** Plan on your strongest model at high effort (`/model`, `/effort`); a stage
runs on the session's model. The `plan-reviewer` agent pins Opus itself. The run is the
bulk of the tokens and starts on the cheaper run model named in implem-plan §0, because
its tasks are small and checked. Don't set a model in the repo's settings: it would
apply to every session there.

Each stage reads the documents before it, writes only its own, logs to the changelog
if the repo has one, and ends by naming the next step.

### Picking up where you left off

Forgot what ran last? Type `/plan-to-build status` (or `/plan-to-build` alone). It runs
a read-only script and shows its few lines: the last step done, tasks done and open,
the next task, what's waiting on you, what changed since its review, and the exact next
command. You don't have to reread the documents, and neither does Claude. From a
terminal, in the project's folder, it needs no Claude session:
```
python3 ~/.claude/skills/plan-to-build/scripts/status.py
```
It works everything out from the project's files, so it can't go stale, but it only sees
what was written to them. If you left in the middle of an interview or a planning
discussion, run `claude --continue` in that folder to reopen the last conversation, or
`claude --resume` to pick an older one.

A project whose preflight ran before this command existed has no `Preflight:` line, so
until its first task is ticked, status recommends preflight again.

---

## Before the first project (once)

1. Clone this repository. The skill's scripts need Python 3.8+ (standard library only).
2. Install the skill and the `plan-reviewer` agent with two symlinks:
   ```
   mkdir -p ~/.claude/skills
   ln -s "<path to this repo>/plan-to-build" ~/.claude/skills/plan-to-build
   mkdir -p ~/.claude/agents
   ln -s "<path to this repo>/agents/plan-reviewer.md" ~/.claude/agents/plan-reviewer.md
   ```
3. Type `/` in Claude Code and check that `/plan-to-build` is listed. If it isn't, check
   that the symlink points at the `plan-to-build` folder of your clone.

---

## Per project

### 1. Interview → `goal.md`

Run `/plan-to-build interview <one-paragraph idea>`. The stage writes only `goal.md`;
don't switch to Plan Mode, which would hold back that write.
Claude asks one question at a time, each with a recommended default. Answer, or accept
the default. The answers go into `goal.md` as `[ANSWER]`.

**Your part:** the answers are the product decisions. Say what's out of scope; that
section protects the rest of the pipeline. (`stages/1-interview-goal.md`.)

### 2. `plan.md`

Run `/plan-to-build plan`. Name any existing code or sibling repo
Claude should read first. Claude says what it read, then works in two sign-offs before
writing the rest of the plan:

1. **Mockups:** a low-fidelity HTML wireframe in `mockups/` for each screen (or a text
   sample for terminal and file output). Open them in a browser and approve or ask
   for changes.
2. **Architecture and tools:** the decisions, the §1 Mermaid diagram of every part and
   flow, fitted to the approved mockups, and a *Tools* table (each tool, its use,
   version, *Why*, rejected alternatives, install path).

Your yes is recorded as `**Architecture approved:**` in plan.md, with a hash of each
mockup in its *Mockups* table; `implem` won't start without the line.

**Your part:** approve or change the mockups, then the architecture and tools; a later
change to any of them comes back to you. Challenge any decision whose *Why* doesn't
convince you. Make sure the versions under *Environment on disk* are the ones actually
installed. (`stages/2-plan.md`.)

### 3. Readiness review

Run `/plan-to-build readiness`. The stage sends the file paths to the `plan-reviewer`
subagent, which hasn't seen the planning conversation and can't edit anything. The
stage then writes the findings to `readiness.md`, applies the fixes to goal.md and
plan.md, and logs a Bug fix.

**Your part:** the subagent reads its checklist from the skill's folder, which is
outside the project. If that asks for permission, allow it. Then read `readiness.md`,
and answer any finding that needs a decision from you.
The stage reruns the review itself while blockers remain, up to three passes; if any
are still left, run the step again. If `plan-reviewer` isn't installed, the
stage stops: install it, or `/clear` and run the stage again so it reviews inline in a
fresh session. (`stages/3-readiness.md`.)

### 4. `implem-plan.md`

Run `/plan-to-build implem` in normal mode. Claude writes:
- `implem-plan.md`, with the `/goal` line and the fallback prompt in §0, `Round: 1` and
  the changelog decision in §2, and milestone 1 building and testing the verifier;
- a short project `CLAUDE.md`;
- `scripts/check_plan_state.py`, `scripts/verify.py` (the skeleton) and, if sibling repos
  are read, `scripts/snapshot_hashes.py`. These are the repo's own copies, so runs never
  need the skill's drive.

**Your part:**
- **Git.** If the repo isn't a git repository, Claude asks whether you'll run `git init`
  yourself. Without git, runs skip `git status` and rely on the ticks and the changelog.
- **Changelog.** If the repo has no `CHANGELOG.md`, `CHANGES.md` or `bugs.md`, Claude asks
  you. Create one (or run `/log-change`), or accept `Changelog: none`. Claude never
  creates the file.
- **Mode.** Claude recommends unattended for code a verifier can judge, and
  phase-gated (stop after each milestone for your review) for content or anything
  where taste matters. Then it confirms the 🔴 budget with you.
- **Human-only steps.** Check the scope table: anything that needs sudo, credentials, OS
  permissions or a deploy belongs under *Human only*.
- **Check the plan state.** Run `python3 scripts/check_plan_state.py`. It should pass P0
  and P8 and fail P1, since every task is still open. If P8 fails, its detail says
  what to fix (for example, a section that holds two milestones).
- **Review it cold.** `/clear`, then `/plan-to-build readiness`. This pass includes
  `implem-plan.md` and can fix it.
(`stages/4-implem-plan.md`.)

### 5. Preflight

Run `/plan-to-build preflight` in the repo. It:
- dry-runs the exact commands the plan gives to agents and scripts, in a scratch copy of
  the repo;
- asks you whether `/goal` is listed when you type `/` (Claude can't see its own
  built-in commands). If it isn't, it copies
  `stop_hook.py` and `guard_sentinel.py` into the **real repo's** `scripts/`, registers
  them there as hooks in `.claude/settings.local.json` (this machine only), and runs the
  hooks once by hand. Hooks installed in the scratch copy would be lost with it;
- sets `BASH_DEFAULT_TIMEOUT_MS` to 600000 in the real repo's
  `.claude/settings.local.json`, so Claude's Bash tool waits for the whole verifier
  instead of its 120 s default;
- confirms that the changelog named in §2 exists;
- runs `scripts/verify.py`. It must fail, with no success string. From round 2 on, only the
  plan-state check may fail: every earlier round's check must still pass;
- snapshots any sibling repos the plan reads;
- if nothing still fails, records `Preflight: Round <R>, …` in implem-plan §2, which
  `/plan-to-build status` reads.

The report says which repo each step ran in, and ends with the steps to start the run.

**From round 2 on it's shorter.** It doesn't ask about `/goal` again if your Claude Code
version is the same, doesn't try the fallback hooks again if they haven't changed, doesn't
repeat commands the verifier already ran, and gives you only the start steps that
matter. It compares with the `Last preflight:` line in implem-plan §2, and the report names
what it skipped. To skip nothing, run `/plan-to-build preflight full`.

**Your part:** fix anything the report says failed, in the real repo, before going on.
(`stages/5-preflight-run.md`.)

### 6. Permissions

An unattended run stalls on approval prompts. Allow the project's routine commands
with `/permissions`, or run `/fewer-permission-prompts` after a supervised session. Keep
`git commit`, `git push`, sudo and deploys off the allowlist. Use skip-all-permissions
modes only in a container or VM with no network.

### 7. The run

1. Quit and start a new process in the repo with the command in implem-plan §0,
   `claude --model <run model>`, so no planning chatter is in context and the settings
   preflight wrote are loaded: hooks and `env` may load only when a session starts, and
   `/clear` doesn't start one. In fallback mode, check that `/hooks` lists the Stop hook
   and the guard.
2. Paste the `/goal` line from implem-plan §0. If `/goal` isn't available, paste the
   fallback prompt from §0 instead; the Stop hook then decides when the run may end.
3. Watch the first few tasks. If you've corrected the same thing twice, press Esc,
   `/clear`, and paste a sharper line instead of piling on corrections. If the run
   model fails the same task again and again, resume with `claude --model opus`; the
   state is in the files.

What Claude does: it takes the first unchecked task, writes its tests first, builds,
ticks the task, and moves on. At the end of each milestone it writes a checkpoint and a
proposed commit message to `REVIEW.md` and, if §2 names a changelog, adds a
`Round R Milestone N built` entry. It reads only what the next task needs (rule 14).

**Phase-gated mode.** Each phase is its own run: start with N = 1 in the phase line,
review milestone N when the phase string appears, then run N + 1. Preflight's report
says what to change per phase; the last phase uses the full line.

**Resuming.** The state is in the files, so a new session given the same §0 line
carries on from the first unchecked task. In fallback mode, delete `.goal-running` from
your own terminal before resuming (or write `0` into it), so the continuation count
starts again: the guard stops Claude from touching it.

**How a run ends:** the table at the end of preflight's report, also in
`stages/5-preflight-run.md` (*How the run ends*): the success string, a phase string,
`## Stopped`, `RUN CAP REACHED`, `TIMEOUT MISMATCH`, or a leftover `.goal-running`, and
what to do for each.

### 8. After the run

1. Read `REVIEW.md`: blocked tasks, `## Stopped`, plan deviations, checkpoints. Check that
   every `[!]` and `## Stopped` entry has a cause outside the code. Nothing else checks
   this; an entry that covers a bug means the run failed.
2. Run the verifier yourself.
3. Review the diff milestone by milestone, then commit with the proposed messages.
   Claude never commits.
4. Do the steps in the plan's *Human steps after /goal* section.
5. In a fresh session (`/clear`), run `/plan-to-build review`. It runs the verifier,
   hands goal.md, REVIEW.md and the repo to `plan-reviewer`, and writes
   `result-review.md`: every requirement met or not, with evidence, and a verdict on
   each `[!]` and `## Stopped` entry. It changes no code. Fresh eyes are what catch
   "declared complete but isn't". (`stages/6-review.md`.)

### 9. Next round

If the new round adds requirements or design, put them in goal.md and plan.md first:
`/plan-to-build interview` (it fills gaps in the existing goal.md), `plan`, `readiness`.
Fixing gaps from `result-review.md` needs none of that.

Run `/plan-to-build round`. It checks that the scripts can read the current plan. If they
can't, it converts the tracking to the task format, or asks you. It then:
- moves the finished round to `implem-plan-archive.md`, `REVIEW.md` to
  `REVIEW-round<R>.md` and `result-review.md` to `result-review-round<R>.md`;
- moves the changelog's entries to `<base>-archive.md`, leaving a one-line pointer;
- reads `fixes.md` if the repo has one (see [below](#small-fixes-between-rounds)). Where
  several fixes share a file, component or root cause, it proposes a verifier check that
  would have caught them; you choose which to adopt, and each one becomes a milestone 1
  task citing its `BF-<n>` entries;
- writes the new round with `Round: R+1`, milestones numbered from 1, task IDs like
  `R2.1.3`, and a new §0 line that keeps the earlier checks passing;
- updates the repo's script copies if the skill's are newer, and says so.

Then preflight again (step 5) and run. (`stages/7-round.md`.)

### 10. Docs

Only when `result-review.md` has every requirement met and no open blocker; with gaps,
the stage stops and points you to `round`. Run `/plan-to-build docs`. It copies the
plan's §1 diagram to `docs/architecture.mmd`, applies the plan deviations from
`REVIEW.md`, renders it, writes a Marp deck `docs/slides.md` (purpose, architecture,
key decisions, what was built, requirements met with evidence, deviations, how to run,
human-only steps, next), and exports `docs/slides.pptx`. Rendering and export use
`npx` (Mermaid CLI, Marp CLI); it asks before the first download. The `.pptx` slides
are pictures: edit `slides.md` and export again. (`stages/8-docs.md`.)

### Adding to the goal at any point

New scope always enters through `/plan-to-build interview <the new item>`. It reads the
existing goal.md, treats what you name as new, and gives each new requirement the next
unused number: plan.md, the traceability table and the verifier cite the numbers, so
they never change. Then:

| Where you are | After `interview` |
|---|---|
| Before `implem` | `plan`, `readiness` |
| `implem-plan.md` written, every task open | `plan`, `readiness`, `implem` (updates it in place), `readiness` |
| A run in progress | Nothing yet: goal.md is read-only during a run. Let it finish, or press Esc |
| After a run | `plan`, `readiness`, `round` (run `review`, in a fresh session, before the interview) |

Readiness ends each pass with hashes of goal.md and plan.md. If either changes later,
`implem`, `preflight` and `round` notice it and send you back to `plan` or
`readiness`, and `/plan-to-build status` recommends the same.

### Achieved goals stay out of the way

From round 2, finished work is archived rather than reread:
- **interview** offers to move requirements the result review marked met (or dropped)
  to `goal-archive.md`, leaving an `**Achieved:**` line in goal.md with their numbers
  and the next free number;
- **plan** moves finished component sections, milestones and closed risks to
  `plan-archive.md`, leaving an `**Archived sections:**` line. §1, *Tools*, the
  decisions and the mockups stay;
- **round** archives the finished implem-plan round, `REVIEW.md`, the result review and
  the changelog's entries (to `CHANGELOG-archive.md`, leaving a one-line pointer).

No stage, run or reviewer reads `goal-archive.md` or `plan-archive.md` unless you ask:
the verifier's checks keep enforcing what was built. To look back, say so ("read
goal-archive.md for requirement 4"). The one planned exception is `docs`, which reads
the implem-plan and REVIEW archives to tell the whole story.

A run greps the changelog for the current round's lines (`Round <R> `) and reads its
last 20 lines; a stage reads only those 20 lines to match the file's style. The verifier
still reads the whole file, but it costs no model context.

### Small fixes between rounds

`round` also reads `fixes.md`, an optional log of fixes made between rounds, with one
`BF-<n>` entry per fix, and proposes verifier checks for fixes that recur. The stage file
calls it the `/bug-to-fix` log, after a companion skill that isn't in this repo. That skill
has a Claude Code version and a Cursor version, which write the same `fixes.md` format.
Without a `fixes.md`, `round` skips this step.

---

## Where your judgment is needed

| Point | Decision |
|---|---|
| Interview | What the product does, and what it doesn't; what to archive as achieved |
| Plan | Whether each decision's *Why* holds |
| Readiness | Findings that need a decision, and when to stop repeating the review |
| Implem-plan | Git; the changelog; the mode; what's human-only; the live-call budget |
| Preflight | Whether `/goal` is listed in your Claude Code |
| Run | When to interrupt and restart with a sharper line |
| Hand-off | Whether each `[!]` and `## Stopped` entry is genuine; what gets committed |
| Review and round | Which gaps and new scope go into the next round, or whether you're done; which recurring-fix checks to adopt |
| Docs | Whether the deck tells the story right; which decisions are the key ones |

## Suggested commit points

Claude proposes messages, and you commit. Good points to commit:
- after the readiness fixes (goal and plan settled);
- after the implem-plan step (the contract and script copies);
- after the run, one commit per milestone, using the messages in `REVIEW.md`;
- after archiving a round;
- after the docs stage (the `docs/` folder).
