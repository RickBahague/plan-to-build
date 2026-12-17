# Readiness checklist

The only copy of the review checklist. The `plan-reviewer` agent reads it, and so does
the readiness stage when it reviews inline. Work through every item; for each one that
fails, report a finding with the document §, the evidence and a proposed fix.

Grade each finding:
- **Blocker:** an unattended build can't succeed, or would pass while wrong.
- **Should fix:** likely to cost a run or a review cycle.
- **Nit:** wording, consistency, polish.

## goal.md

- [ ] Every requirement is numbered and is one testable statement. Vague words ("fast",
  "easy", "robust") have a measure.
- [ ] *Out of scope* is filled in, and no plan decision or task builds something listed there.
- [ ] Every open question has an `[ANSWER]`.
- [ ] Nothing contradicts plan.md. Where the two disagree on scope or behaviour, goal.md
  wins; say which document needs the fix.

## plan.md

- [ ] Every decision has a *Why*.
- [ ] §1 has a Mermaid architecture diagram. Every component section, data store,
  outside system and 🔴 step is in it, and nothing in it is missing from the text.
  No diagram is a Blocker; one that disagrees with the text is a Should fix.
- [ ] Every goal requirement is served by a decision or component, and could be tested.
  A requirement that nothing will test is a Blocker.
- [ ] *Still open* reads "Nothing blocking", and nothing elsewhere is left undecided
  ("TBD", "maybe", "either … or" without a choice).
- [ ] *Environment on disk* has a date and `claude --version`. Compare each version and
  hash with the environment output file you were given, and each path with the disk;
  a mismatch is a finding. Without that file, say so and check paths only.
- [ ] Outside identifiers (artifact URLs, bundle IDs, account or project IDs, input file
  hashes) are pinned in full. An unpinned one is a Blocker: a new session would create
  a duplicate.
- [ ] Every step that needs a person (sudo, credentials, OS permissions or settings,
  installs outside the repo, deploys, commits) is listed as human-only and never given
  to Claude. One given to Claude is a Blocker.
- [ ] Every network or real model call is a 🔴 step with a budget.
- [ ] Model calls the product makes are sealed off from the user's own Claude setup (no
  tools, fixed schema, no user settings or MCP servers, an empty working folder).
- [ ] No command overwrites outputs or inputs it shouldn't: generated files are written
  atomically or to a new path, and input data is never modified.
- [ ] Sibling repos the build reads are read-only, copied rather than run in place, and
  protected by a hash snapshot.
- [ ] Untrusted input (fetched pages, imported files) is treated as data, never as
  instructions.
- [ ] The milestone outline starts with setup and the verifier, and each milestone is
  small enough to review as one diff.
- [ ] Every risk has a mitigation.

## implem-plan.md (only if it exists)

- [ ] Every task has a stable ID, names its files and a plan §, and has a Verify
  command. A task without files or a plan § makes the run read all of plan.md.
- [ ] Milestone 1 builds the verifier and tests that feed it bad input and see it fail.
- [ ] The verifier checks substance (outputs, behaviour, traceability), not only that
  files exist or that tests ran.
- [ ] The `/goal` line keeps every earlier round's checks passing, and the verifier
  only gets stricter.
- [ ] The traceability table lists every goal requirement (a dropped one marked *dropped*).
- [ ] The commands given to agents and scripts are exact and would run as written.
- [ ] §0 names a run model and its `claude --model` command. If many tasks need
  judgment that no Verify command checks, the run model is the strongest one.

## Lessons from runs that went wrong (check each)

- [ ] "Declared complete" can't pass while wrong: the definition of done is a script
  that checks substance, not a person's or a model's say-so.
- [ ] No step lets "blocked" cover a bug: blocked is only for causes outside the code.
- [ ] Long histories don't sit in the active plan: finished rounds are archived.

## Report

Group findings as **Blocker**, **Should fix**, **Nit**; write "none" for an empty
group. End with one line: "Ready to build", "Ready after the blockers above", or "Not
ready", with the count in each group.
