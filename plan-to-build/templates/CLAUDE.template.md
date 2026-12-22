# <Project>
- Verify: `<verify cmd>` (success string: "<SUCCESS STRING>")
- Tests: `<test cmd>`   Lint: `<lint cmd>`
- Run code only via `<run cmd>`; add dependencies with `<add-dep cmd>`.
- Docs: goal.md (scope) > plan.md (design) > implem-plan.md (process). goal/plan/mockups
  are read-only during a run; record deviations in REVIEW.md.
- Write tests first; keep the verifier at least as strict.
- Propose commit messages; the human commits.
- Changelog (only if implem-plan §2 names one): an implem-plan run logs one entry per
  milestone, first line `Round R Milestone N built`. This overrides "one entry per request".
- Session start: implem-plan §0–§5 + active milestone, `git status --short`, this
  round's changelog entries (`grep -n 'Round <R> '` on the changelog, plus its last 20
  lines), REVIEW.md `## Plan deviations`. Then only the task's
  files and plan §. Skip `*-archive.md`, `*-round*.md`, evidence/, logs unless asked:
  the verifier enforces finished rounds.
- When compacting, keep: current task ID, modified files, verify command.
