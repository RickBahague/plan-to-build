# plan-to-build

A [Claude Code](https://claude.com/claude-code) skill that takes a project from an idea
to a verified, unattended build.

Four documents turn intent into a contract that Claude can carry out on its own and
**prove** is finished:

```
goal.md  →  plan.md  →  implem-plan.md  →  /goal run
(what/why)  (how)       (order + proof)    ends only when the verifier prints its success string
```

A cold readiness review sits between planning and building, and a result review checks
the finished build against the goal. When every requirement is met, a docs stage
records the build as slides. "Done" is decided by a verifier script, not by
Claude saying so.

## What's in this repo

| Path | What it is |
|---|---|
| `plan-to-build/` | The skill: `SKILL.md`, one file per stage (`stages/`), templates, a worked example and helper scripts |
| `agents/plan-reviewer.md` | A read-only subagent, pinned to Opus, that reviews plans and finished builds cold |
| `workflow.md` | Step-by-step guide: what you type at each stage, and what to check before moving on |

## Requirements

- Claude Code with skills and subagents. The `/goal` command is used if your version
  has it; otherwise preflight installs a Stop-hook fallback that does the same job.
- Python 3.8+ (the helper scripts use only the standard library).
- macOS or Linux. The install uses symlinks.
- For the `docs` stage only: Node.js (`npx` fetches Mermaid CLI and Marp CLI, after
  asking). Without it, the stage writes the Markdown and gives you the commands.

## Install

```bash
git clone <this repo's URL> plan-to-build-skill
cd plan-to-build-skill
mkdir -p ~/.claude/skills ~/.claude/agents
ln -s "$PWD/plan-to-build" ~/.claude/skills/plan-to-build
ln -s "$PWD/agents/plan-reviewer.md" ~/.claude/agents/plan-reviewer.md
```

Start Claude Code, type `/`, and check that `/plan-to-build` is listed.

## Usage

Run the stages in order, in your project's folder:

| # | Command | Writes |
|---|---|---|
| 1 | `/plan-to-build interview <one-paragraph idea>` | `goal.md`: numbered, testable requirements |
| 2 | `/plan-to-build plan` | `mockups/` and `plan.md`: decisions, each with a reason, a Mermaid architecture diagram and a tools table. You approve the mockups, then the architecture and tools |
| 3 | `/plan-to-build readiness` | `readiness.md`: a cold review by `plan-reviewer`, plus fixes |
| 4 | `/plan-to-build implem`, then `readiness` again | `implem-plan.md`, a project `CLAUDE.md`, `REVIEW.md`, `scripts/` |
| 5 | `/plan-to-build preflight` | A dry run in a scratch copy; settings, plus hooks if needed |
| 6 | `claude --model <run model>`, then paste the `/goal` line | The build, tests, checkpoints in `REVIEW.md` |
| 7 | `/plan-to-build review` (fresh session) | `result-review.md`: a verdict for every requirement |
| 8 | `/plan-to-build round` | The next round, with the old one archived so later sessions don't reread it |
| 9 | `/plan-to-build docs` (only when every requirement is met) | `docs/`: the as-built architecture diagram, a Marp deck `slides.md` and `slides.pptx` |

Forgot where you left off? `/plan-to-build status` (or `/plan-to-build` alone) reads the
project's files and shows the last step done, open tasks, what's waiting on you and the
next command. See [`workflow.md`](workflow.md) for the full walkthrough, and
[`plan-to-build/examples/`](plan-to-build/examples/) for a small invented project
taken through goal, plan and implem-plan.

## Golden rules

1. Explore and plan before code.
2. Give Claude a way to check its own work.
3. Keep the state in files, not in the chat.
4. Use a fresh context for every review and for the run.
5. Claude never commits; the human does.

## Models

Plan and review on your strongest model; `plan-reviewer` pins Opus itself. The run
uses most of the tokens, so it starts on a cheaper run model named in the implem-plan
(Sonnet by default). Its tasks are small and each one is checked.

## License

[MIT](LICENSE)
