# Stage 8 — Docs: the slide deck

**Purpose:** once a result review finds everything met, record the finished build
as a slide deck: what it's for, how it's built, what was done and the proof. The deck
is for people who weren't in the sessions, so it states only what the project's files
show.

**Reads:** `goal.md`, `plan.md` (§1 diagram, *Decisions*, *Human-only steps*),
`implem-plan.md` and `implem-plan-archive.md` if it exists, `REVIEW.md` and any
`REVIEW-round<R>.md` (plan deviations), `result-review.md`, `CLAUDE.md`, the
changelog, the repo's README if there is one.
**Writes:** in `docs/` only: `architecture.mmd`, `architecture.svg`, `slides.md`
(Marp) and `slides.pptx`. Also the stage's changelog entry, if the repo has a changelog.

## Before you start

- If `.goal-running` exists, stop: a run is in progress, or crashed.
- If there's no `result-review.md`, stop: "Run `/plan-to-build review` first, in a
  fresh session."
- **Only for a build that's all met.** Every row of the requirement table in
  `result-review.md` must be *Yes* (a requirement marked *Dropped* in goal.md may say
  so), and its *Blockers* must be "none" or each marked *rejected*. Otherwise stop:
  name the gaps and say "Next: `/plan-to-build round`. Run `docs` after the round's
  review comes back all met."
- **Build and change nothing else.** This stage writes only the `docs/` files above:
  never code, never goal.md, plan.md or the other documents. Leave any other file in
  `docs/` alone. If `docs/slides.md` exists from an earlier round, read it, then replace
  the four files.
- **Tools.** Rendering and export use Node: run `npx --version`. The first `npx -y`
  call downloads Mermaid CLI and Marp CLI (and a headless browser) from the network:
  ask the user once before the first one. If there's no Node, or the user says no, still
  write `architecture.mmd` and `slides.md`, skip steps 3 and 5, and give the user the
  two commands to run later.

## 1. Gather the facts

Take every fact from the files, never from memory of the sessions:

- **Round R:** `Round:` in implem-plan §2.
- **Purpose and scope:** goal.md *Purpose* and *Out of scope*.
- **Architecture and decisions:** plan.md §1 and *Decisions*.
- **What was built:** each milestone's name and task count, this round's from
  implem-plan.md and earlier rounds' from the archive.
- **Plan deviations:** every entry under *Plan deviations* in `REVIEW.md` and the
  `REVIEW-round<R>.md` archives.
- **Proof:** the requirement table and the verifier line from `result-review.md`.
- **How to run and verify:** the commands in `CLAUDE.md` and the README.
- **Human-only steps:** from plan.md.

## 2. Draw the diagram as built

Copy the Mermaid block from plan.md §1 to `docs/architecture.mmd`, then apply every
plan deviation that adds, removes or renames a part or a flow. Check each node against
the repo (*Project layout* in plan.md says where it lives). A node with no code behind
it is a finding: tell the user, and don't draw it. List the changes from plan.md §1
in a `%%` comment at the top of the file. plan.md itself stays as it is.

## 3. Render the diagram

```bash
npx -y @mermaid-js/mermaid-cli -i docs/architecture.mmd -o docs/architecture.svg
```

Marp doesn't draw Mermaid itself, so the slides use this SVG. If the command fails on
the diagram's syntax, fix `architecture.mmd` and run it again.

## 4. Write `docs/slides.md`

A Marp deck. Start it with:

```markdown
---
marp: true
paginate: true
---
<!-- plan-to-build docs: Round <R> -->
```

`/plan-to-build` with no argument reads that comment to tell whether the deck is
current. Then one slide per item, separated by `---` lines:

1. **Title:** project name, Round R, today's date, and the verifier's success string.
2. **Purpose:** goal.md's purpose in two or three lines; what's out of scope.
3. **Architecture:** `![w:900](architecture.svg)`, and one line on what flows through.
4. **Key decisions:** up to five, each as *decision — why*, chosen from plan.md as the
   ones that shape the build most.
5. **What was built:** milestones by round, with task counts.
6. **Requirements met:** number, short name, evidence, from `result-review.md`.
   At most eight rows per slide; continue on further slides. End with one line naming
   the earlier rounds' requirements from goal.md's `**Achieved:**` line, if there is one.
7. **Plan deviations:** each with its reason, or "None".
8. **Run and verify:** the commands, in a code block.
9. **Human-only steps:** what a person still does: credentials, deploys, OS settings.
10. **Next:** the *Out of scope* items that are candidates for a later round, or
    "Nothing planned".

Each slide gets at most six bullets, and a presenter note (`<!-- … -->` after its
content) naming the file and section its facts come from. Write no number that isn't
in one of those files.

## 5. Export the PowerPoint

```bash
npx -y @marp-team/marp-cli docs/slides.md --pptx --allow-local-files -o docs/slides.pptx
```

Each slide becomes a picture in the `.pptx`, so it looks exactly like the Marp deck
but its text can't be edited in PowerPoint. Change `slides.md` and export again
instead. Use `--pptx-editable` only if the user asks for editable slides; it needs
LibreOffice and is less faithful.

## 6. Check

- `docs/slides.pptx` exists, and `unzip -l docs/slides.pptx | grep -c 'ppt/slides/slide[0-9]*\.xml'`
  equals the number of slides in `slides.md`.
- Every requirement number in `result-review.md` appears in the deck.
- Every node in `architecture.mmd` has code behind it.
- `git status` (if the repo uses git) shows changes only in `docs/` and the changelog.

## Checklist (copy into your reply)

- [ ] No `.goal-running`; `result-review.md` exists, every requirement *Yes*, no open Blocker
- [ ] Asked before the first `npx -y` download (or no Node, or the user declined: commands given)
- [ ] `docs/architecture.mmd`: plan.md §1 plus the plan deviations; every node checked against the repo
- [ ] `docs/architecture.svg` rendered
- [ ] `docs/slides.md`: the Round comment, slides 1–10, presenter notes naming their sources
- [ ] `docs/slides.pptx` exported; slide count matches
- [ ] Every requirement number is in the deck; no fact without a file behind it
- [ ] Changed nothing outside `docs/` but the changelog entry
- [ ] Logged a changelog entry, if the repo has a changelog, with no "built" after a milestone
- [ ] Named the next step

## Done when

The deck opens, every slide's facts trace to a file, and the `.pptx` matches the Marp
source. Then propose a commit message for `docs/`, and name the next step: the project
is done for now; a later `/plan-to-build interview <new item>` or `/plan-to-build
round` starts new work, and `docs` runs again after that round's review comes back
all met.
