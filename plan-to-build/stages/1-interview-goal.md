# Stage 1 — Interview → `goal.md`

**Purpose:** turn the user's idea into `goal.md`: what the project is for, what it
covers, numbered requirements that can each be tested, and what's out of scope. The
user owns this document; the interview draws it out of them.

**Reads:** the user's notes (the arguments), any existing `goal.md`, `ideas.md`,
`README.md` or notes the repo already has, and the latest result review if there is
one. **Writes:** `goal.md`, and `goal-archive.md` when a result review shows
requirements met.

## Before you start

- **Build nothing.** The idea is still moving, so this stage writes only `goal.md` (and
  `goal-archive.md`, below): no code, no other files. (Not Plan Mode: it holds back the file writes this stage
  needs.)
- If `.goal-running` exists, stop: a run is in progress, and goal.md is read-only
  until it ends.
- If `goal.md` already exists, read it and say what's there. Don't start over. The
  user's notes set the agenda: anything they name that goal.md doesn't already state
  is **new scope** (a requirement, area or constraint), even if it sounds close to an
  existing one. Interview on the new scope and on whatever is missing. Change an
  existing requirement only with the user's agreement.
- **Archive what's achieved, before adding new scope.** If a result review exists
  (`result-review.md`, else the highest-numbered `result-review-round<R>.md`), the
  requirements it marks *Yes*, and those marked **Dropped:**, are finished: the
  verifier keeps enforcing them, so later stages don't need their text. Tell the user
  which numbers you'll move and ask once (recommended: yes). Then append them word for
  word, numbers kept, to `goal-archive.md` under `# Round <R>` (R is `Round:` in
  implem-plan §2), and remove them from goal.md. Requirements marked *Partly* or *No*
  stay. *Purpose*, *What it covers*, *Output and delivery* and *Out of scope* stay:
  they still bound new work. Add, or update, this line under the title:
  `**Achieved:** requirements <numbers> are in goal-archive.md, enforced by
  scripts/verify.py; read it only if asked. Next requirement number: <n>.`
  where `<n>` is one more than the highest number ever used, archived or active. Never
  read `goal-archive.md` otherwise.

## The interview

Ask **one question at a time**, each with a **recommended default** the user can
accept in one word. Use the question tool if one is available. Cover:

1. **Purpose and users:** who has the problem, what they do today, what success looks like.
2. **What it covers:** the areas or features, at the level of detail the user has.
3. **Edge cases and trade-offs** the user hasn't mentioned: bad input, scale, offline,
   failure, privacy, cost. These are where the interview earns its keep.
4. **Output and delivery:** format, where it runs, how it's started, who sees the result,
   and which screens or visible outputs it has (names only: the plan stage mocks them up).
5. **Out of scope:** what it deliberately won't do, for now. This section protects every
   later stage from scope creep, so always ask.
6. **Constraints:** budget for network or model calls, deadlines, things that must not
   be touched (other repos, data).

Stop asking when every requirement is testable and nothing important is open. A
short `goal.md` is fine if the idea is small: later stages fill gaps, as long as
nothing is left unanswered.

## Write `goal.md`

Use `templates/goal.template.md`; `examples/goal.example.md` shows a filled one (copy
its shape, never its content). Then:

- Number the requirements. Each one is a single testable statement: something a test
  or a verifier check could decide. Rewrite vague ones ("fast", "easy") as measurable
  ones, and confirm the rewrite with the user.
- **Requirement numbers are permanent.** plan.md, the traceability table and the
  verifier cite them. A new requirement takes the next unused number (the *Next
  requirement number* in the `**Achieved:**` line, if there is one), even when it
  belongs next to an older one; never renumber or reuse a number. To drop one, keep
  its number and replace the statement with `**Dropped:** <why>`.
- Record each decision inline as `[ANSWER] <answer>`, including accepted defaults.
- Leave nothing in *Open questions* without an `[ANSWER]`. If the user wants to defer
  something, the answer says so and *Out of scope* lists it.
- Use the user's words for the purpose. Don't add requirements they didn't agree to.

## Checklist (copy into your reply)

- [ ] Read any existing goal, ideas or README first, and said what was there
- [ ] Asked one question at a time, each with a recommended default
- [ ] Covered users, scope, edge cases, delivery, out of scope and constraints
- [ ] Every requirement is numbered and testable
- [ ] Existing goal: new scope added with the next unused numbers; nothing renumbered
- [ ] If a result review exists: with the user's OK, moved its *Yes* and *Dropped* requirements to `goal-archive.md`; the `**Achieved:**` line is current
- [ ] *Out of scope* is filled in
- [ ] No open question without an `[ANSWER]`
- [ ] Logged a changelog entry, if the repo has a changelog (SKILL.md, *Every stage*)
- [ ] Named the next stage: `/plan-to-build plan`

## Done when

Every requirement could become a test or a verifier check, and nothing under *Open
questions* is unanswered. Then: "Next: `/plan-to-build plan`. Name any existing code
or sibling repo it should read first." If plan.md already exists, also name the rest
of the way: `plan` (it fills the gaps), `readiness`, then `implem` if every task in
implem-plan.md is still open, or `round` if any is ticked.
