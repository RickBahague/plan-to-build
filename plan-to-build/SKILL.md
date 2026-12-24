---
name: plan-to-build
description: >
  Takes a project from idea to a verified unattended build through goal.md, plan.md,
  a readiness review, and a /goal-runnable implem-plan.md with a verifier script.
  Use when the user asks to interview them for a goal, flesh out or write goal.md or
  plan.md, check whether a plan is ready, write an implem-plan, make a plan runnable
  with /goal, preflight a run, review a finished build against its goal, add a
  Round 2, document a finished build as a slide deck, or say where a project stands
  and what comes next.
argument-hint: "[status|interview|plan|readiness|implem|preflight|review|round|docs] [notes]"
disable-model-invocation: true
---

# plan-to-build

Four documents turn intent into a contract that Claude can carry out unattended and
prove is finished: `goal.md` → `plan.md` → `implem-plan.md` → a `/goal` run that ends
only when a verifier script prints its success string.

## Pick the stage

The first word of the arguments picks the stage. Read that stage's file and the files
it names, no other stage's, then follow it. The rest of the arguments are the user's
notes for it. Aliases: `implem-plan` is `implem`, `preflight-run` is `preflight`,
`result-review` is `review`.

| Argument | Stage | Read | Writes |
|---|---|---|---|
| `status` | None: where the project stands (below) | Only `scripts/status.py`'s output | Nothing |
| `interview` | Interview → goal | `stages/1-interview-goal.md` | `goal.md`, `goal-archive.md` |
| `plan` | Plan | `stages/2-plan.md` | `plan.md`, `mockups/`, `plan-archive.md` |
| `readiness` | Readiness review | `stages/3-readiness.md` | `readiness.md`, fixes to goal/plan/implem-plan |
| `implem` | Implem-plan | `stages/4-implem-plan.md` | `implem-plan.md`, `CLAUDE.md`, `scripts/` |
| `preflight` | Preflight | `stages/5-preflight-run.md` | A report; `.claude/settings.local.json`; hooks if fallback; command fixes |
| `review` | Result review | `stages/6-review.md` | `result-review.md` |
| `round` | Next round | `stages/7-round.md` | New round, archives |
| `docs` | Docs (all met only) | `stages/8-docs.md` | `docs/`: architecture diagram, `slides.md`, `slides.pptx` |

File paths in the text of this file and the stage files (the `stages`, `templates` and
`examples` folders, "this skill's `scripts`") are relative to this skill's folder. Project
files (`goal.md`, `plan.md`, …) are in the user's repo, the current folder. Commands
run from the repo root and use the repo's own copies: `python3
scripts/check_plan_state.py` means the repo's `scripts/`.

**`status`, no argument, or one not in the table:** don't start a stage. From the repo
root, run this skill's own copy of the script:
```bash
python3 "<this skill's folder>/scripts/status.py"
```
Show its output as it is, then stop. Don't open the project's documents to check or
expand it, and skip *Every stage* below: status has no checklist and no changelog
entry. The script applies these rules, plus the state of the run. Use the table
yourself only if the script can't run, and say so:

| Repo has | Next |
|---|---|
| None of the documents | `interview` |
| `goal.md`, no `plan.md` | `plan` |
| `plan.md` without an `**Architecture approved:**` line | `plan` (the user signs off on the mockups, §1 and *Tools*) |
| `plan.md`, and no `readiness.md`, or an open Blocker in its latest pass | `readiness` |
| goal.md or plan.md doesn't match the `**Hashes:**` of the latest readiness pass | `plan` if only goal.md changed, else `readiness` (below) |
| A ready plan, no `implem-plan.md` | `implem` |
| `implem-plan.md`, and the latest readiness pass doesn't list implem-plan | `readiness` |
| `implem-plan.md`, all tasks open, no `Preflight: Round <R>` line for the current round | `preflight` |
| The same, with that line, or some tasks still open | Start or resume the run (below) |
| `check_plan_state.py` passes (a finished run), no `result-review.md` | `review`, in a fresh session |
| A `result-review.md` with gaps, or new scope | `round` |
| A `result-review.md` all met, and no `docs/slides.md` with `plan-to-build docs: Round <R>` for the current round | `docs` (after that: done) |

**Changed since review.** Readiness ends its latest pass with `**Hashes:**` for
goal.md and plan.md, from this command run at the repo root:
```bash
python3 -c 'import hashlib,sys; [print(f, hashlib.sha256(open(f,"rb").read()).hexdigest()[:12]) for f in sys.argv[1:]]' goal.md plan.md
```
If the output now differs, a document changed after its review (new scope, usually).
`implem`, `preflight` and `round` check this before they start: on a mismatch, say
which file changed, recommend `plan` (if only goal.md changed) or `readiness`, and
ask whether to go on. A pass without a `**Hashes:**` line can't be checked; say so.
If plan.md has a *Mockups* table, also run `shasum -a 256 mockups/*` and compare each
file with its row: a mismatch, or a file missing from the table, means a mockup
changed after its approval. Recommend `plan`, which takes it back to the user.

## Every stage

1. **Copy the stage's checklist into your reply** and tick items off as you go. When a
   check fails, fix it and check again before moving on.
2. **Read the documents before yours; write only your own.** Never edit a document
   that belongs to another stage except as that stage file says: plan records answers
   in goal.md and writes `mockups/`, readiness fixes goal.md, plan.md and implem-plan.md, preflight fixes a
   failing command in implem-plan.md or CLAUDE.md, and round rewrites CLAUDE.md.
   `docs` writes only in `docs/`.
3. **Changelog.** If the repo root has `CHANGELOG.md`, `CHANGES.md` or `bugs.md` (any
   case), add one entry for the stage in that file's existing style. Learn the style from its
   last 20 lines, never the whole file or its `*-archive.md`. Never create one.
   An entry may name milestones, but never with "built" after one: only a run writes
   `Round R Milestone N built`, and the scripts count that phrase.
4. **Never commit.** Propose a commit message; the human commits.
5. **End by naming the next stage** and the exact command for it.
6. Don't name other projects, and don't copy dates or versions from this skill's
   examples into the user's documents. Record what's on the user's disk instead.

## Models

- **Stages run on the session's model**, and a stage can't change it. Run them on the
  strongest model at high effort (`/model`, `/effort`): this is where judgment matters,
  and a planning mistake costs a whole run.
- **`plan-reviewer` is pinned to `opus`** in its own file, so a review stays strong
  whichever session calls it.
- **The run uses the run model in implem-plan §0** (default `sonnet`), started with
  `claude --model <run model>`. Its tasks are small, each with a Verify command, and
  the verifier decides when it's done, so a cheaper model can carry it. Never put a
  model in the repo's settings: it would apply to planning and review sessions too.

## Golden rules

1. Explore and plan before code.
2. Give Claude a way to check its own work.
3. Keep the state in files, not in the chat.
4. Use a fresh context for every review and for the run.
5. Claude never commits; the human does.

## Which document wins

| Conflict about | Wins |
|---|---|
| Scope, requirements, product behaviour | `goal.md` |
| Engineering design, content, timings | `plan.md` |
| Screen layout and flow | `mockups/`, as listed in plan.md |
| Order, environment, formats, process, verification | `implem-plan.md` |

During a run, goal.md, plan.md and `mockups/` are read-only. If the plan turns out to be wrong,
the run takes the better approach and records it under *Plan deviations* in
REVIEW.md. It never chooses silently, and never rewrites the plan.

## Terms

One word per idea, used the same way in every stage and document.

| Term | Means |
|---|---|
| **goal** (`goal.md`) | What and why. The user's document. |
| **plan** (`plan.md`) | How, as decisions. |
| **readiness review** | A cold second pass over goal and plan before building. |
| **implem-plan** (`implem-plan.md`) | Order and proof: the contract for the run. |
| **run** | One session that works through the implem-plan until the verifier passes. |
| **verifier** | The single script that decides "done": `verify.py` in the repo's own `scripts/` folder. Prints one **success string**. |
| **task** | One checkbox line with a stable ID: `- [ ] **T2.4 …**`. |
| **milestone / round** | Groups of tasks. A round is one pass of the pipeline over the repo. Milestones are numbered from 1 within each round; only the active round is in `implem-plan.md`. |
| **checkpoint** | A note for the human in REVIEW.md at the end of a milestone. It doesn't stop the run. |
| **hand-off file** | `REVIEW.md`: checkpoints, blocked tasks, plan deviations, commit messages. |
| **changelog** | `CHANGELOG.md`, `CHANGES.md` or `bugs.md`, whichever exists. Never created by Claude; if none exists, logging is off. |
| **sentinel** | `.goal-running` at the repo root, present only while a run is in progress. |
| **🔴 step** | A task allowed to use the network or real model calls, within a budget. |
| **archive** | `goal-archive.md`, `plan-archive.md`, `implem-plan-archive.md` and `*-round*.md`: finished work the verifier still enforces. Pointer lines (`**Achieved:**` in goal.md, `**Archived sections:**` in plan.md) say what's there. Read an archive only when the user asks or the stage file says to (`docs` reads the implem-plan and REVIEW archives). |

## After preflight: the run (the human starts it)

The run isn't a stage of this skill. The human quits and starts a new `claude` process
with the run model (preflight's settings load at session start), then pastes the line
from implem-plan §0. The run
follows implem-plan.md and the project `CLAUDE.md`, never this skill, so it works with
the skill unavailable. The preflight stage ends by giving the user the exact steps.

## Files

- `stages/` — one file per stage, plus `stages/3-readiness-checklist.md`, the review
  checklist that the `plan-reviewer` agent reads.
- `templates/` — `goal`, `plan`, `implem-plan`, `REVIEW` and `CLAUDE` templates
  (`*.template.md`).
- `examples/` — one small invented project, worked through: `goal.example.md`,
  `plan.example.md`, `implem-plan.example.md`.
- `scripts/` — `check_plan_state.py`, `verify_skeleton.py`, `snapshot_hashes.py`,
  `stop_hook.py`, `guard_sentinel.py`. The implem-plan and preflight stages copy them
  into the repo's `scripts/`; a run uses only those copies. `status.py` stays here: it
  reads any repo and is never copied. Each documents its interface in its docstring.
