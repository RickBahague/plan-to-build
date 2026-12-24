# Stage 3 — Readiness review

**Purpose:** a cold second pass over goal.md and plan.md before anything is built.
Claude reviews work it didn't write far better than work it just wrote, so the review
goes to the `plan-reviewer` agent, which hasn't seen the planning conversation. This
stage hands off, records the findings, and applies the fixes. It runs twice per
round: after `plan`, on goal.md and plan.md, and again after `implem`, with
implem-plan.md included, so the contract the run executes gets a cold review too.

**Reads:** `goal.md`, `plan.md`, `implem-plan.md` if it exists, and earlier passes in
`readiness.md`. **Writes:** `readiness.md`, and fixes to `goal.md`, `plan.md` and, if
it exists, `implem-plan.md`.

## Before you start

- If there's no `plan.md`, stop: "Run `/plan-to-build plan` first."
- Resolve three absolute paths: `stages/3-readiness-checklist.md` in this skill's
  folder (the base directory given when the skill loaded), and `goal.md` and `plan.md`
  in the repo. Add `implem-plan.md` if it exists. Check each path exists.
  Don't pass `goal-archive.md` or `plan-archive.md` unless the user asks: the verifier
  covers archived requirements.
- The reviewer can read but can't run commands. Run the commands that check
  *Environment on disk* (each version command and hash it lists), and `shasum -a 256
  mockups/*` if plan.md has a *Mockups* table, and save their output to a file outside
  the repo (`mktemp`). The reviewer compares the two.

## 1. Hand off the review

Start the `plan-reviewer` agent with **file paths only**:

> Readiness review. Checklist: `<absolute path of 3-readiness-checklist.md>`.
> Documents: `<goal.md>`, `<plan.md>`[, `<implem-plan.md>`]. Repo: `<repo root>`.
> Environment output: `<the saved file>`.

Never add a summary of the plan, your opinion of it, or what was discussed: the
review is worth having only because the reviewer comes to it cold. The checklist and
the environment file are outside the repo, so reading them may ask the user for
permission; tell them to allow those folders.

**If `plan-reviewer` isn't available:**
- In a session with earlier conversation (planning chatter in context), stop. Tell the
  user to install the agent (`workflow.md`, *Before the first project*), or to `/clear`
  and run `/plan-to-build readiness` again.
- In a fresh session, where this command is the first message, review inline: read
  the checklist file, then the documents, and follow the checklist exactly as the
  agent would. Say in `readiness.md` that the pass was inline.

## 2. Record the findings

Add a pass to `readiness.md` (create it if needed; newest pass on top):

```markdown
## Pass <n> — <date> — <plan-reviewer | inline> — goal, plan[, implem-plan]
**Verdict:** <the reviewer's verdict line> (Blockers <b>, Should fix <s>, Nits <k>)

### Blockers
- **B<n>.1** <document §> — <finding>. Evidence: <…>. Fix: <…>. **Status:** <fixed | answered: … | rejected: reason>
### Should fix
### Nits
```

Copy the findings as the reviewer wrote them; don't soften or drop any. Then check
the reviewer's evidence yourself: a finding that's wrong on the facts is marked
*rejected* with the evidence, never silently left out.

## 3. Apply the fixes

- **Plan fixes and wording fixes** to goal.md: apply them, and set the status.
- **Implem-plan fixes:** apply them under stage 4's rules (`stages/4-implem-plan.md`),
  and keep it in step with goal.md and plan.md: a new or changed requirement gets a
  task and a traceability row, and a step moved to human-only leaves the tasks.
  Afterwards `python3 scripts/check_plan_state.py` (the repo's copy) must still pass P0
  and P8. If you changed implem-plan.md, rename its
  `Preflight:` line, if it has one, to `Last preflight:`.
- **Anything that changes scope or what a requirement means** is the user's decision.
  Ask one question at a time with a recommended default, then apply the answer and
  record it as `[ANSWER]` in goal.md.
- **Anything that changes a mockup, plan.md §1 or *Tools*** (a screen, state or
  control; a component, data store, outside system or tool added, removed or swapped)
  is also the user's decision: the user signed off on all three in stage 2. After a
  mockup change, recompute its hash in the *Mockups* table. Show the change, ask for approval, and on approval
  update the date in the `**Architecture approved:**` line. A missing approval line
  is fixed the same way, never written without the user's yes.
- Fix every Blocker. Fix Should-fix findings unless the user declines; record why.
  Nits are optional.
- Keep goal.md, plan.md and implem-plan.md consistent after each fix. Never renumber
  requirements: a new one takes the next unused number, and a dropped one keeps its
  number as `**Dropped:** <why>` (its traceability row says *dropped*).

## 4. Repeat if there were blockers

If the pass had any Blocker, start a new `plan-reviewer` pass on the fixed documents
(step 1 again, paths only). Stop after three passes in one call and tell the user what
remains; two or three passes are normal. The stage is done when no Blocker in the
latest pass is still open: each is *fixed*, *answered* or *rejected* with evidence.

## 5. Record what was reviewed

When the fixes are in, run the hash command in SKILL.md (*Pick the stage*) and add
its output as the last line of the latest pass: `**Hashes:** goal.md <hash>, plan.md
<hash>`. Later stages compare them: a mismatch means goal.md or plan.md changed after
this review. If this stage changes either file again, record them again.

## Checklist (copy into your reply)

- [ ] Resolved the checklist, goal.md, plan.md (and implem-plan.md) paths, and checked they exist
- [ ] Saved the *Environment on disk* commands' output to a file for the reviewer
- [ ] Handed off to `plan-reviewer` with file paths only (or reviewed inline in a fresh session)
- [ ] Recorded every finding in `readiness.md` under a new pass, with a status for each
- [ ] Checked the reviewer's evidence; rejected findings say why
- [ ] Asked the user about every fix that changes scope or a requirement's meaning
- [ ] Asked the user to approve every change to a mockup, §1 or *Tools*; the `**Architecture approved:**` line is current
- [ ] Fixed every Blocker in goal.md / plan.md / implem-plan.md, and the Should-fix findings not declined
- [ ] Ran another pass if there were blockers; no Blocker in the latest pass is still open
- [ ] The latest pass ends with `**Hashes:**` for goal.md and plan.md as they are now
- [ ] Logged "readiness review, pass <n>" in the changelog's style (as a fix, if it has kinds), if the repo has one
- [ ] Named the next stage: `/plan-to-build implem`, or `preflight` if implem-plan.md was reviewed

## Done when

No Blocker in the latest pass of `readiness.md` is still open, and every finding has
a status. Then: "Next: `/plan-to-build implem`", or, if this pass included
implem-plan.md, "Next: `/plan-to-build preflight`".
