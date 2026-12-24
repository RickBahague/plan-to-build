#!/usr/bin/env python3
"""Say where a plan-to-build project stands, and what to do next.

Usage:
    status.py [--root DIR]

Python 3.8+, standard library only. Read-only: it writes nothing, and derives
everything from the project's files, so it can't go stale. Run it from the repo root
(or pass --root), from Claude or from your own terminal. It isn't copied into the
repo: a run doesn't need it.

Output: one "Label: text" line per fact, then "NEXT:" with the next step and why.
    Project     the folder, and the round in implem-plan.md
    Last done   the furthest step the files prove
    Last edited the three project documents changed most recently (file times, which
                a fresh clone resets)
    Tasks       done / blocked / open, and the milestone in progress
    Next task   the first open task
    Needs you   blocked tasks, ## Stopped, open questions and Blockers, a file format
                the scripts can't read, uncommitted changes
    Changed     goal.md, plan.md or mockups that differ from what was reviewed
    NEXT        the command to type, and the reason
Exit codes: 0 status printed, 2 usage error.

What it can't see: work discussed in a session but never written to a file.
Parsing of tasks, REVIEW.md and rounds is check_plan_state.py's, from this folder.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True   # leave no __pycache__ in the skill's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_plan_state as cps  # noqa: E402

DOCS = ("goal.md", "plan.md", "readiness.md", "implem-plan.md", "REVIEW.md",
        "result-review.md", "docs/slides.md")
CLOSED = ("fixed", "answered", "rejected")
PASS_RE = re.compile(r"^## Pass (\d+)\b(.*)$")
PREFLIGHT_RE = re.compile(r"^" + cps.MARK + r"Preflight:" + cps.MARK + r"\s*Round (\d+)\b[\s,]*(.*)$")
TITLE_RE = re.compile(r"\*\*(.+?)\*\*")


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def visible(text: str) -> list[str]:
    """The lines outside code fences and HTML comments."""
    return [line.text for line in cps.classify(text) if line.matchable]


def section(lines: list[str], title: str) -> list[str]:
    """The lines under "## <title>", up to the next # or ## heading."""
    out: list[str] = []
    inside = False
    for t in lines:
        if re.match(r"^##?\s", t):
            inside = bool(re.match(r"^##\s+(?:\d+\.\s+)?" + re.escape(title) + r"\b", t, re.I))
        elif inside:
            out.append(t)
    return out


def items(lines: list[str]) -> list[str]:
    """Top-level list items, each with its continuation lines joined on."""
    out: list[str] = []
    for t in lines:
        if re.match(r"^[-*] ", t):
            out.append(t[2:].strip())
        elif t.startswith("#") or not t.strip():
            out.append("")          # an item ends at a blank line or a heading
        elif out and out[-1]:
            out[-1] += " " + t.strip()
    return [i for i in out if i]


def cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def short(text: str, limit: int = 110) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


# --------------------------------------------------------------------------- documents

def latest_pass(text: str) -> dict | None:
    """The readiness pass with the highest number (the first one, on a tie)."""
    best: dict | None = None
    current: dict | None = None
    for t in visible(text):
        m = PASS_RE.match(t)
        if m:
            current = {"n": int(m.group(1)), "head": m.group(2).strip(" —–-"), "lines": []}
            if best is None or current["n"] > best["n"]:
                best = current
        elif re.match(r"^##?\s", t):
            current = None
        elif current is not None:
            current["lines"].append(t)
    if best is None:
        return None
    best["implem"] = "implem-plan" in best["head"]
    blockers: list[str] = []
    inside = False
    for t in best["lines"]:
        if t.startswith("### "):
            inside = t.lower().startswith("### blocker")
        elif inside:
            blockers.append(t)
    best["open"] = []
    for item in items(blockers):
        m = re.match(r"\*\*(B[\w.]*)", item)
        if not m:
            continue                # "- None" and the like
        status = re.search(r"\*\*Status:?\*\*:?\s*(\w+)", item)
        if not status or status.group(1).lower() not in CLOSED:
            best["open"].append(m.group(1).rstrip("."))
    hashes = [t for t in best["lines"] if t.startswith("**Hashes:**")]
    best["hashes"] = {}
    if hashes:
        for name, value in re.findall(r"(goal\.md|plan\.md)[\s`:]+([0-9a-f]{12,64})\b", hashes[-1]):
            best["hashes"][name] = value
    return best


def changed_mockups(root: Path, plan_text: str) -> list[str]:
    """Mockups whose hash isn't the one approved in plan.md, missing, or unlisted."""
    listed: dict[str, str] = {}
    for t in section(visible(plan_text), "Mockups"):
        if t.startswith("|"):
            row = cells(t)
            name = row[0].strip("`")
            if name.startswith("mockups/"):
                listed[name] = row[-1].strip("`").lower()
    if not listed:
        return []
    folder = root / "mockups"
    actual = {f"mockups/{p.name}": p for p in folder.iterdir()
              if p.is_file() and not p.name.startswith(".")} if folder.is_dir() else {}
    out = [f"{n} (not in plan.md's table)" for n in sorted(set(actual) - set(listed))]
    for name, want in sorted(listed.items()):
        if name not in actual:
            out.append(f"{name} (missing)")
        elif not re.fullmatch(r"[0-9a-f]{12,64}", want) or \
                not hashlib.sha256(actual[name].read_bytes()).hexdigest().startswith(want):
            out.append(name)
    return out


def result_review(text: str) -> dict:
    lines = visible(text)
    head = next((t for t in lines if t.startswith("# ")), "")
    m = re.search(r"\bRound (\d+)", head)
    verdicts: dict[int, str] = {}
    for t in lines:
        row = cells(t) if t.startswith("|") else []
        if len(row) >= 3 and row[0].isdigit():
            verdicts[int(row[0])] = row[2].strip("*_ ").lower()
    blockers, inside = [], False
    for t in lines:
        if t.startswith("#"):
            inside = t.lower().startswith("### blocker")
        elif inside:
            blockers.append(t)
    found = [i for i in items(blockers)
             if not re.match(r"[*_(]*(none|no blockers?)\b", i, re.I) and "rejected" not in i.lower()]
    return {"round": int(m.group(1)) if m else None, "verdicts": verdicts,
            "gaps": [n for n, v in sorted(verdicts.items())
                     if not v.startswith(("yes", "met", "dropped"))],
            "blockers": len(found)}


def requirement_numbers(goal_text: str) -> set[int]:
    """Requirements in goal.md that aren't dropped."""
    out = set()
    for t in section(visible(goal_text), "Requirements"):
        m = re.match(r"^(\d+)\.\s+(.*)", t)
        if m and not re.match(r"\**Dropped", m.group(2)):
            out.add(int(m.group(1)))
    return out


def git_lines(root: Path, *args: str) -> list[str] | None:
    """git's output lines, or None if it fails (not a repo, no commits, no git)."""
    try:
        proc = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args],
                              capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return [s.strip() for s in proc.stdout.decode("utf-8", "replace").splitlines()]


# --------------------------------------------------------------------------- status

def status(root: Path) -> list[tuple[str, str]]:
    text = {d: read(root / d) for d in DOCS}
    goal, plan, ready, implem = (text[d] for d in DOCS[:4])
    review_text = text["REVIEW.md"] or ""

    out: list[tuple[str, str]] = []
    needs: list[str] = []
    changed: list[str] = []

    rp = latest_pass(ready) if ready else None
    approved = bool(plan and any(t.startswith("**Architecture approved:**") for t in visible(plan)))
    unanswered = [q for q in items(section(visible(goal), "Open questions"))
                  if "[ANSWER]" not in q and not re.search(r"\[[^\]]+\]$", q)   # "[NO]" is an answer
                  and not re.match(r"[*_(]*none\b", q, re.I)] if goal else []

    # What changed since its review
    goal_changed = plan_changed = False
    if rp and rp["hashes"]:
        for name in ("goal.md", "plan.md"):
            want, path = rp["hashes"].get(name), root / name
            if want and path.is_file() and \
                    not hashlib.sha256(path.read_bytes()).hexdigest().startswith(want):
                changed.append(f"{name} edited since readiness pass {rp['n']}")
                goal_changed |= name == "goal.md"
                plan_changed |= name == "plan.md"
    elif rp:
        changed.append(f"can't tell: readiness pass {rp['n']} has no **Hashes:** line")
    mockups = changed_mockups(root, plan) if plan else []
    if mockups:
        changed.append("since approval: " + ", ".join(mockups))

    # The implem-plan and the run
    p = tasks = None
    review = cps.parse_review(review_text)
    current = None
    done = blocked = open_ = []
    finished: list[int] = []
    fails: list[str] = []
    model = preflight = None
    if implem is not None:
        p = cps.parse_plan(implem)
        raw = implem.splitlines()
        secs = [p.sections[n] for n in sorted(p.sections)]
        tasks = [t for s in secs for t in s.tasks]
        done = [t for t in tasks if t.state == "x"]
        blocked = [t for t in tasks if t.state == "!"]
        open_ = [t for t in tasks if t.state == " "]
        finished = [s.milestone for s in secs if s.milestone is not None and s.tasks
                    and all(t.state != " " for t in s.tasks)]
        current = next((s.milestone for s in secs if any(t.state == " " for t in s.tasks)), None)
        fails = [f"{cid} {name}: {detail}" for st, cid, name, detail
                 in cps.run_checks(p, review, None, root, []) if st == "FAIL"]
        m = re.search(r"Run model:\s*`([^`<]+)`", implem)
        model = m.group(1) if m else None
        for t in visible(implem):
            m = PREFLIGHT_RE.match(t)
            if m and int(m.group(1)) == (p.round or 1):
                preflight = m.group(2).strip() or "date not recorded"
    round_no = (p.round if p else None) or 1

    def title(task) -> str:
        m = TITLE_RE.search(raw[task.line - 1])
        return m.group(1) if m else task.id

    rr = result_review(text["result-review.md"]) if text["result-review.md"] else None
    if rr and rr["round"] not in (None, round_no):
        rr = None                   # an earlier round's review, not archived
    slides = text["docs/slides.md"] or ""
    docs_done = bool(re.search(rf"plan-to-build docs: Round {round_no}\b", slides))
    running = (root / ".goal-running").exists()

    # Needs you
    if review.stopped:
        needs.append("the run stopped: read ## Stopped in REVIEW.md")
    reasons = {}
    for block in cps.h2_blocks(cps.classify(review_text), "Blocked"):
        for line in block:
            m = cps.BLOCKED_RE.match(line.text) if line.matchable else None
            if m:
                reasons.setdefault(m.group(1), line.text[m.end() - 1:])
    for t in blocked:
        needs.append(f"{t.id} blocked: {short(reasons.get(t.id, 'no reason in REVIEW.md'))}")
    for q in unanswered:
        needs.append(f"open question in goal.md: {short(q)}")
    if rp and rp["open"]:
        needs.append(f"open Blockers in readiness pass {rp['n']}: {', '.join(rp['open'])}")
    needs += [short(f, 200) for f in fails if f.startswith(("P0", "P8"))]
    dirty = git_lines(root, "status", "--porcelain", "--", ".")
    if dirty:
        needs.append(f"uncommitted changes: {len(dirty)} (git status)")

    # Last done: the furthest step the files prove
    if docs_done:
        last = f"docs for Round {round_no}"
    elif rr:
        last = f"result review of Round {round_no}"
    elif done or blocked:
        t = [x for x in tasks if x.state != " "][-1]
        last = f"run: {title(t)}" + (" (blocked)" if t.state == "!" else "")
    elif preflight:
        last = f"preflight for Round {round_no}, {preflight}"
    elif implem is not None and round_no > 1:
        last = f"implem-plan.md for Round {round_no}"
    elif rp and (implem is None or rp["implem"]):
        last = f"readiness pass {rp['n']} ({short(rp['head'])})"
    elif implem is not None:
        last = "implem-plan.md"
    elif plan is not None:
        last = "plan.md, approved" if approved else "plan.md, not approved yet"
    elif goal is not None:
        last = "goal.md"
    else:
        last = "nothing yet"

    out.append(("Project", root.name + (f", Round {round_no}" if p else "")))
    out.append(("Last done", last))
    times = sorted(((root / d).stat().st_mtime, d) for d in DOCS if text[d] is not None)
    if times:
        out.append(("Last edited", ", ".join(
            f"{d} ({datetime.fromtimestamp(ts):%Y-%m-%d %H:%M})" for ts, d in times[:-4:-1])))
    if tasks:
        out.append(("Tasks", f"{len(done)}/{len(tasks)} done, {len(blocked)} blocked, "
                    f"{len(open_)} open"
                    + (f"; Milestone {current} is next" if current is not None else "")))
    if open_:
        out.append(("Next task", short(title(open_[0]))))
    out += [("Needs you", n) for n in needs]
    out += [("Changed", c) for c in changed]

    # Next step: the first rule that applies
    run = f"claude --model {model or '<run model>'}, then paste the line in implem-plan.md §0"

    def documents() -> str | None:
        """What goal.md, plan.md and readiness.md need before anything is built on them."""
        if mockups:
            return "/plan-to-build plan — mockups changed after you approved them"
        if goal_changed and not plan_changed:
            return "/plan-to-build plan — goal.md changed since its review"
        if plan_changed:
            return "/plan-to-build readiness — plan.md changed since its review"
        return None

    def decide() -> str:
        if running:
            return ("a run is in progress, or crashed (.goal-running exists). If no session is "
                    f"running it, delete .goal-running yourself, then resume: {run}")
        if goal is None:
            return "/plan-to-build interview — there is no goal.md"
        if plan is None:
            return "/plan-to-build plan — goal.md has no plan.md yet"
        if tasks and open_ and (done or blocked):   # goal and plan are read-only mid-run
            if review.stopped:
                return f"fix the cause under ## Stopped in REVIEW.md, then resume: {run}"
            return f"resume the run: {run}"
        if tasks and not open_:
            if rr is None:
                if review.stopped:
                    return f"fix the cause under ## Stopped in REVIEW.md, then resume: {run}"
                if fails:
                    return f"resume the run ({short(fails[0])}): {run}"
                return "/plan-to-build review, in a fresh session — every task is done"
            stale = documents()
            if stale:
                return stale
            if rp and rp["open"]:
                return "/plan-to-build readiness — Blockers are still open"
            new = sorted(requirement_numbers(goal) - set(rr["verdicts"])) if rr["verdicts"] else []
            if rr["gaps"] or rr["blockers"]:
                what = [f"requirements not met: {', '.join(map(str, rr['gaps']))}"] if rr["gaps"] else []
                what += [f"{rr['blockers']} Blocker(s)"] if rr["blockers"] else []
                return f"/plan-to-build round — the result review found {'; '.join(what)}"
            if not rr["verdicts"]:
                return "read result-review.md — it has no requirements table this script can read"
            if new:
                return f"/plan-to-build round — new requirements: {', '.join(map(str, new))}"
            if not docs_done:
                return "/plan-to-build docs — every requirement is met"
            return "nothing: the project is done. New scope starts with /plan-to-build interview"
        if not approved:
            return "/plan-to-build plan — you haven't approved the mockups, architecture and tools"
        if rp is None:
            return "/plan-to-build readiness — the plan hasn't been reviewed"
        stale = documents()
        if stale:
            return stale
        if rp["open"]:
            return "/plan-to-build readiness — Blockers are still open"
        if implem is None:
            return "/plan-to-build implem — the plan is ready"
        if not tasks:
            return ("/plan-to-build implem — implem-plan.md has no task lines the scripts can read "
                    "(if its round is finished, /plan-to-build round converts it)")
        if not rp["implem"]:
            return "/plan-to-build readiness — implem-plan.md hasn't been reviewed"
        if not preflight:
            return f"/plan-to-build preflight — no preflight recorded for Round {round_no}"
        return f"start the run: {run}"

    out.append(("NEXT", decide()))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=".")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"usage error: root not found: {root}", file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for label, value in status(root):
        print(f"{label + ':':<13}{value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
