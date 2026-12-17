# Stage 2 — `plan.md`

**Purpose:** turn `goal.md` into decisions: how the project will be built, and why
each choice was made. A run applies the *Why* to cases the plan didn't foresee, so a
decision without one is only half a decision.

**Reads:** `goal.md`, the repo's existing code and notes, any sibling repo the user
names, and `examples/plan.example.md` for the shape. **Writes:** `plan.md` only.

## Before you start

- **Build nothing**, as in stage 1: this stage writes only `plan.md`, and runs only
  the read-only commands *Environment on disk* needs.
- If there's no `goal.md`, stop: "Run `/plan-to-build interview` first."
- If `goal.md` has an open question without an `[ANSWER]`, ask it now (one question,
  with a recommended default) and record the answer in `goal.md`. That is the only
  edit this stage makes to `goal.md`.
- **Read before you decide.** Read the existing code and any sibling repo the user
  named (the arguments, or ask once: "Is there existing code or a sibling repo I should
  read first?"). Then tell the user, in a short list, what you read. If `plan.md`
  already exists, read it, say what's there and what's missing, and fill the gaps.

## Write `plan.md`

Use `templates/plan.template.md`, and `examples/plan.example.md` as the model for
the level of detail. Copy the example's shape, never its content.

- **Decisions table** (Area | Decision | Why). Every requirement in `goal.md` is served
  by at least one decision or component; cite the requirement's number in the *Why*.
  Don't add features goal.md doesn't ask for.
- **Still open** must read "Nothing blocking." before you finish. For each open point,
  ask the user one question at a time with a recommended default, and turn the answer
  into a decision. Non-blocking notes may stay, marked *not blocking*.
- **Environment on disk.** Run the commands and record what's actually installed:
  `claude --version`, the language and package manager versions, the hash or version
  of each input file or data set, and the path of each sibling repo. Write today's
  date in "Verified". Never write a version from memory or from this skill's files.
- **Architecture diagram (required, before any build):** §1 is a Mermaid `flowchart`
  of every component, data store and outside system, with what flows between them.
  Each component section is a node in it, and each 🔴 step an edge marked 🔴. It's
  the picture the readiness review checks the text against, the run builds to, and
  the `docs` stage puts in the slides, so make it agree with the rest of plan.md. If
  the design has no parts to draw, it's too vague to build: ask.
- **Components, layout:** the data model and interfaces, and a short sample of the
  real output for each component that produces one.
- **Reliability:** what happens on bad input, failure, retries and partial results.
- **Milestones:** an outline, one milestone per line. Milestone 1 always sets up the
  project and builds the verifier. Keep each milestone small enough to review as one
  diff.
- **🔴 steps:** every place the build needs the network or real model calls, each with
  a budget (number of calls, or cost). If the product itself calls a model, decide how
  those calls are sealed off from the user's own Claude setup (no tools, fixed schema,
  no user settings or MCP servers, an empty working folder).
- **Human-only steps:** anything that needs sudo, credentials, OS permissions, an
  install outside the repo, or a deploy. Name them; the run won't do them.
- **Pin outside identifiers:** artifact URLs, bundle IDs, account or project IDs and
  file hashes are written out in full, so a new session reuses them instead of
  creating duplicates.
- **Sibling repos** the build reads are read-only: the plan says they're copied, never
  run in place, and protected by a hash snapshot (`scripts/snapshot_hashes.py`).
- **Risks and unknowns:** each risk has a mitigation.

## Checklist (copy into your reply)

- [ ] Read goal.md, the existing code and any named sibling repo, and told the user what I read
- [ ] No open question left in goal.md
- [ ] Every decision has a *Why*; every goal requirement is served by a decision or component
- [ ] §1 has a Mermaid architecture diagram; every component section and 🔴 step is in it
- [ ] *Environment on disk* comes from commands run today, including `claude --version`
- [ ] 🔴 steps each have a budget; product-side model calls are sealed off (or there are none)
- [ ] Human-only steps are named; outside identifiers are pinned
- [ ] Milestone outline: milestone 1 is setup and the verifier
- [ ] Every risk has a mitigation
- [ ] *Still open* reads "Nothing blocking."
- [ ] Logged a changelog entry, if the repo has a changelog (SKILL.md, *Every stage*)
- [ ] Named the next stage: `/plan-to-build readiness`

## Done when

Someone who has only goal.md and plan.md could build the project without asking you
anything. Then: "Next: `/plan-to-build readiness`. It sends goal.md and plan.md to the
`plan-reviewer` agent, which hasn't seen this conversation."
