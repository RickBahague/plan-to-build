# <Project> — Plan

Turns `goal.md` into decisions. Basis for `implem-plan.md`.

## Decisions
| Area | Decision | Why |
|---|---|---|
| <area> | <what was decided> | <the reason, so a run can apply it to cases the plan didn't foresee> |

## Still open
Nothing blocking.

## Environment on disk
Verified <date> on this machine. A run trusts these over anything remembered.

| Item | Found | How checked |
|---|---|---|
| Claude Code | <version> | `claude --version` |
| <language / toolchain> | <version> | `<command>` |
| <input file or data set> | <hash or data version> | `shasum -a 256 <file>` |

## 1. Architecture at a glance
<a Mermaid `flowchart`: every component, data store and outside system, with what
flows between them. Each component section below is a node; each 🔴 step is an edge
marked 🔴. One or two lines under it for anything the arrows don't say.>

```mermaid
flowchart LR
  input[(<input>)] --> a[<component>] --> output[<output>]
```

## 2. <Component>
<data model, interfaces, and a sample of the output. One section per component.>

## Project layout
<the files and folders the build will create>

## Reliability
<what happens on bad input, failure, retries, partial results>

## Milestones
Outline for `implem-plan.md`. One milestone per line; milestone 1 always sets up the
project and builds the verifier.

1. <Setup and verifier>
2. <…>

Network or real model calls (🔴 steps): <none, or each one with its budget>.
Human-only steps: <none, or each one: sudo, credentials, OS settings, deploys>.

## Risks and unknowns
| Risk | Mitigation |
|---|---|
| <what could go wrong> | <what the plan does about it> |
