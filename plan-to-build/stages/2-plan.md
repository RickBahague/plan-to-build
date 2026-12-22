# Stage 2 — `plan.md`

**Purpose:** turn `goal.md` into decisions: how the project will be built, and why
each choice was made. A run applies the *Why* to cases the plan didn't foresee, so a
decision without one is only half a decision.

**Reads:** `goal.md`, the repo's existing code and notes, any sibling repo the user
names, and `examples/plan.example.md` for the shape. **Writes:** `plan.md`,
`mockups/` if the product has screens or visible output, and `plan-archive.md` when
goal.md's achieved requirements free sections of plan.md.

## Before you start

- **Build nothing**, as in stage 1: this stage writes only `plan.md` and the
  wireframes in `mockups/`, and runs only the read-only commands *Environment on
  disk* needs and the hash command for the mockups.
- If there's no `goal.md`, stop: "Run `/plan-to-build interview` first."
- If `goal.md` has an open question without an `[ANSWER]`, ask it now (one question,
  with a recommended default) and record the answer in `goal.md`. That is the only
  edit this stage makes to `goal.md`.
- **Read before you decide.** Read the existing code and any sibling repo the user
  named (the arguments, or ask once: "Is there existing code or a sibling repo I should
  read first?"). Then tell the user, in a short list, what you read. If `plan.md`
  already exists, read it, say what's there and what's missing, and fill the gaps.
- **Compact plan.md for new goals.** Run `grep -n '^# Round' goal-archive.md
  plan-archive.md` (headings only; don't read the archives). If goal-archive.md has a
  round that plan-archive.md doesn't, move to `plan-archive.md` under that `# Round <R>`:
  each component section (`## N. <Component>`) that serves only archived requirements
  and that the new requirements don't change, the finished round's *Milestones*
  outline and 🔴 budgets, and risks whose mitigation is done. Keep everything that
  still bounds new work: the approval line, *Decisions*, *Still open*, *Environment
  on disk*, *Mockups*, §1 (the whole diagram, archived components included), *Tools*,
  *Project layout*, *Reliability*, human-only steps and pinned identifiers. Don't
  renumber the sections that stay: archived tasks cite them. Add, or update, this line
  under the title: `**Archived sections:** §<n> <name>, … (round <R>) in
  plan-archive.md, unchanged and enforced by scripts/verify.py; read it only if asked.`
  This changes nothing the user approved, so the `**Architecture approved:**` line
  stays.

## Mockups, architecture and tools sign-off (before the rest of plan.md)

The user approves what the product will look like, the shape of the build and what
it's built with before anything rests on them. Changing direction costs almost
nothing now and a whole round later. Mockups come first: each screen implies
components, data and calls, so the architecture is drawn to fit approved screens.

1. **Mockups.** Draft one wireframe per screen or visible output that goal.md names
   (rules under *Mockups* below). Show the user each file's path and what it shows,
   and ask one question: "Approve these mockups, or what should change?" Apply any
   changes and show them again, until the user approves. If the product has no
   screens or visible output, say so and skip this step.
2. **Architecture and tools.** Then draft only these parts of `plan.md`: the
   **Decisions** table, the **§1 architecture diagram** and the **Tools** table (rules
   for each below), fitted to the approved mockups.
3. Show them to the user: the diagram, the tools table, and in one or two lines each
   the decisions that shape the design. Ask one question: "Approve this architecture
   and these tools, or what should change?" Recommend approval, or name the choice
   you're least sure of and your recommended default.
4. Apply any changes and show the changed parts again, until the user approves.
5. Record it at the top of `plan.md`, under the title:
   `**Architecture approved:** <date>, by the user (Mockups, Decisions, §1, Tools)`.
   Only the user's explicit approval in this conversation counts; never write the
   line on your own judgment, and never carry one over from another project.

Don't write the component sections, milestones or 🔴 budgets before the approval.
If `plan.md` already has the approval line, and the mockups, §1 and *Tools* haven't
changed since, keep it. **Any later change to a mockup, §1 or *Tools*** (in this
stage, a readiness fix or a round) removes the line, and the change goes back to the
user for approval.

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
- **Tools (required, before any build):** one row for every tool the build or the
  product uses: language and runtime, libraries and frameworks, CLIs, services and
  APIs, MCP servers, models, test and build tools. For each: what it's used for, the
  version or source, the *Why* with the requirement number, the alternatives rejected,
  and how it gets installed: already on disk (then it's in *Environment on disk*), by
  a run task, or human-only. Every tool that runs at build time or in the product
  appears in §1 or is named in the lines under it. A tool nobody approved doesn't go in.
- **Mockups (required when there are screens or visible output, before any build):**
  low-fidelity wireframes for layout and flow, not styling: plain HTML in `mockups/`,
  one file per screen (`mockups/<screen>.html`), no scripts, no outside links or
  assets, so it opens offline in a browser. Use placeholder text, grey boxes, and
  real labels and controls. A screen with several states (empty, error, loading) shows
  each. For terminal or file output, the mockup is a sample of that output in a text
  file (`mockups/<output>.txt` or `.md`). The *Mockups* table in plan.md lists every
  file with the screen it shows, the requirement numbers it serves, and its hash from
  `shasum -a 256 mockups/*`; recompute the hashes after any change. Every requirement
  about what a user sees is served by a mockup, and every component a mockup implies
  (data shown, actions) is in §1. If the product has nothing to show, the section
  reads "None: no screens or visible output."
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
- [ ] *Mockups* lists a wireframe in `mockups/` for every screen or visible output, each with its requirements and hash (or reads "None")
- [ ] §1 has a Mermaid architecture diagram; every component section and 🔴 step is in it
- [ ] *Tools* lists every tool with its use, version or source, *Why*, rejected alternatives and install path
- [ ] The user approved the mockups first, then Decisions, §1 and *Tools*, before the rest was written; plan.md has the `**Architecture approved:**` line
- [ ] *Environment on disk* comes from commands run today, including `claude --version`
- [ ] 🔴 steps each have a budget; product-side model calls are sealed off (or there are none)
- [ ] Human-only steps are named; outside identifiers are pinned
- [ ] Milestone outline: milestone 1 is setup and the verifier
- [ ] Every risk has a mitigation
- [ ] *Still open* reads "Nothing blocking."
- [ ] If goal-archive.md has a round plan-archive.md lacks: moved the finished sections, kept §1, *Tools*, *Decisions* and *Mockups* whole, and the `**Archived sections:**` line is current
- [ ] Logged a changelog entry, if the repo has a changelog (SKILL.md, *Every stage*)
- [ ] Named the next stage: `/plan-to-build readiness`

## Done when

The user has approved the mockups, architecture and tools, and someone who has only goal.md
and plan.md could build the project without asking you anything. Then: "Next:
`/plan-to-build readiness`. It sends goal.md and plan.md to the `plan-reviewer`
agent, which hasn't seen this conversation."
