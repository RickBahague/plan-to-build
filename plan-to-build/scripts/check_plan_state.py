#!/usr/bin/env python3
"""Check the task state of an implem-plan.md against REVIEW.md and the changelog.

Usage:
    check_plan_state.py [--plan implem-plan.md] [--review REVIEW.md]
                        [--sections 6-12] [--root DIR] [--archive FILE]...

Python 3.8+, standard library only, so it runs before a project's dependencies exist.

Paths
    --plan     default implem-plan.md (in the current folder). Missing: usage error.
    --root     the repo root, where the changelog is looked up. Default: the folder
               that holds --plan.
    --review   default <root>/REVIEW.md. A missing REVIEW.md reads as empty, since
               Claude creates it during the run.
    --archive  an earlier round's plan (repeatable). Its task IDs count for P4 only,
               so a new round's IDs can't collide with an archived round's.
    --sections a range ("6-12"), one number, or a comma list ("6-9,11"). Default:
               every section that has a milestone heading or a task line. Sections
               whose only checkboxes are plain lists (a definition of done, human
               steps) are left out.

Output: one line per check (PASS/FAIL/WARN), then "PLAN STATE: OK" when every
check passes, otherwise "RESULT: <n> FAIL, 0 PENDING".
Exit codes: 0 all pass, 1 any FAIL, 2 usage error.

Formats parsed (headings, tasks, Blocked/Stopped entries, changelog entries skip
lines inside fenced code blocks and HTML comments; content under a heading counts
fenced lines but not fence markers or comments):

    Section heading      ^## (\\d+)\\.
    Milestone heading    ^## \\d+\\. Milestone (\\d+)\\b
    Task line            ^\\s*- \\[([ xX!])\\] \\*\\*([A-Z][A-Za-z]*\\d+(?:\\.\\d+)*)\\b
    Checkbox line        a checkbox in any list style ("- ", "* ", "+ ", "1. ")
    Checkpoint marker    **Checkpoint N** inside a milestone's section
    Blocked entry        "- ID: reason" (or "- ID — reason"; the ID may be bold or
                         in backticks) under a "## Blocked…" heading in REVIEW.md
    Stopped              a "## Stopped…" heading with at least one "- " line under it
    Round                "Round: N" at the start of a line in the plan
    Changelog decision   "Changelog: <file>" or "Changelog: none" likewise
                         (labels and values may be bold or in backticks)
    Fences               ``` or ~~~, at any indentation
    Milestone entry      first line of a changelog entry (column 0, "- ", "* " or
                         "#") matching \\bRound R Milestone N built\\b, any case
    Commit message       ^### Milestone (\\d+)\\b under "## Proposed commit messages"

Checks:
    P0 Tasks found       the range has no task lines
    P1 Tasks done        a task in range is [ ]
    P2 Blocked matches   a [!] task has no Blocked entry, or more than one
    P3 No stale Blocked  a Blocked entry names a [x] task or no task (WARN only)
    P4 Unique IDs        a task ID appears on more than one task line
    P5 Not stopped       REVIEW.md has a "## Stopped" entry
    P6 Changelog         Round:/Changelog: missing, changelog file missing, or a
                         finished milestone with at least one [x] task has no
                         "Round R Milestone N built" entry (an all-[!] milestone
                         built nothing, so it needs none)
    P7 Checkpoints       a finished milestone with a **Checkpoint N** line has no
                         "## Checkpoint N" with content in REVIEW.md
    P8 Task format       a checkbox line in range isn't a task line; a section in
                         range has task lines but no milestone heading; a task line
                         is under no numbered section; a section or milestone number
                         is used twice; or a code fence or HTML comment in the plan
                         or REVIEW.md never closes (it would hide everything after it)
    P9 Commit messages   a finished milestone has no "### Milestone N" with content
                         under "## Proposed commit messages"

A milestone is finished when it has at least one task and every task is [x] or [!].
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

SUCCESS = "PLAN STATE: OK"

ID = r"[A-Z][A-Za-z]*\d+(?:\.\d+)*"
SECTION_RE = re.compile(r"^## (\d+)\.")
MILESTONE_RE = re.compile(r"^## \d+\. Milestone (\d+)\b")
TASK_RE = re.compile(r"^\s*- \[([ xX!])\] \*\*(" + ID + r")\b")
# Any checkbox, in any list style, so P8 flags a task written with "*", "+" or "1."
CHECKBOX_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\[.\]")
CHECKPOINT_MARK_RE = re.compile(r"\*\*Checkpoint (\d+)\*\*")
MARK = r"[*_`]*"   # bold, italic or code markup Claude may put around a label or ID
BLOCKED_RE = re.compile(r"^- " + MARK + "(" + ID + ")" + MARK + r"(?::|\s+[—–-])" + MARK + r"\s+\S")
ROUND_RE = re.compile(r"^" + MARK + r"Round:" + MARK + r"\s*" + MARK + r"(\d+)")
CHANGELOG_RE = re.compile(r"^" + MARK + r"Changelog:" + MARK + r"\s*(\S+)")
HEADING_RE = re.compile(r"^(#{1,6})\s")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")   # any indentation: fences sit under sub-bullets
ENTRY_START_RE = re.compile(r"^(- |\* |#)")


class UsageError(Exception):
    pass


# --------------------------------------------------------------------------- lines

@dataclass
class Line:
    no: int        # 1-based line number
    text: str      # comment-stripped text (normal lines) or raw text (fenced lines)
    kind: str      # "normal", "fenced" (inside a fence) or "marker" (fence open/close)

    @property
    def matchable(self) -> bool:
        return self.kind == "normal"

    @property
    def is_content(self) -> bool:
        return self.kind != "marker" and self.text.strip() != ""


def classify(text: str, problems: list[str] | None = None) -> list[Line]:
    """Split a document into lines, stripping HTML comments and marking fences.

    Comments are stripped only outside fences; fence markers are recognised only
    outside comments. A fence closes on a marker of the same character that is at
    least as long as the opening one. A fence or comment that never closes would
    hide the rest of the document, so it's reported in `problems` (P8).
    """
    out: list[Line] = []
    in_comment = False
    comment_line = 0
    fence: str | None = None
    fence_line = 0
    for no, raw in enumerate(text.splitlines(), 1):
        if fence is not None:
            m = FENCE_RE.match(raw)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                    and raw.strip() == m.group(1):
                out.append(Line(no, raw, "marker"))
                fence = None
            else:
                out.append(Line(no, raw, "fenced"))
            continue
        # outside a fence: strip comments
        kept = []
        rest = raw
        while rest:
            if in_comment:
                end = rest.find("-->")
                if end < 0:
                    rest = ""
                else:
                    rest = rest[end + 3:]
                    in_comment = False
            else:
                start = rest.find("<!--")
                if start < 0:
                    kept.append(rest)
                    rest = ""
                else:
                    kept.append(rest[:start])
                    rest = rest[start + 4:]
                    in_comment = True
                    comment_line = no
        stripped = "".join(kept)
        m = FENCE_RE.match(stripped)
        if m and stripped.lstrip().startswith(m.group(1)) and not in_comment:
            out.append(Line(no, stripped, "marker"))
            fence = m.group(1)
            fence_line = no
            continue
        out.append(Line(no, stripped, "normal"))
    if problems is not None:
        if fence is not None:
            problems.append(f"code fence opened at line {fence_line} never closes "
                            f"(everything after it is ignored)")
        if in_comment:
            problems.append(f"HTML comment opened at line {comment_line} never closes "
                            f"(everything after it is ignored)")
    return out


def heading_level(line: Line) -> int | None:
    if not line.matchable:
        return None
    m = HEADING_RE.match(line.text)
    return len(m.group(1)) if m else None


def span_after(lines: list[Line], idx: int, level: int) -> list[Line]:
    """Lines after lines[idx] up to the next heading of `level` or higher (fewer #)."""
    out = []
    for line in lines[idx + 1:]:
        lv = heading_level(line)
        if lv is not None and lv <= level:
            break
        out.append(line)
    return out


def has_content(span: list[Line]) -> bool:
    return any(line.is_content for line in span)


def h2_blocks(lines: list[Line], title: str) -> list[list[Line]]:
    """The lines under each "## <title>…" heading (matched as a prefix, so
    "## Stopped — V7" counts), each up to the next ## or # heading."""
    pat = re.compile(r"^##\s+" + re.escape(title) + r"\b", re.IGNORECASE)
    return [span_after(lines, i, 2) for i, line in enumerate(lines)
            if line.matchable and pat.match(line.text)]


# --------------------------------------------------------------------------- plan

@dataclass
class Task:
    id: str
    state: str     # " ", "x" or "!"
    line: int
    section: int


@dataclass
class Section:
    number: int
    line: int
    milestone: int | None = None
    tasks: list[Task] = field(default_factory=list)
    bad_checkboxes: list[int] = field(default_factory=list)
    checkpoints: set[int] = field(default_factory=set)
    has_checkbox: bool = False


@dataclass
class Plan:
    sections: dict[int, Section]
    round: int | None
    changelog: str | None
    problems: list[str] = field(default_factory=list)   # P8, whatever the range


def parse_plan(text: str) -> Plan:
    problems: list[str] = []
    lines = classify(text, problems)
    sections: dict[int, Section] = {}
    milestone_at: dict[int, int] = {}
    current: Section | None = None
    round_no = None
    changelog = None
    for line in lines:
        if not line.matchable:
            continue
        t = line.text
        if round_no is None and (m := ROUND_RE.match(t)):
            round_no = int(m.group(1))
        if changelog is None and (m := CHANGELOG_RE.match(t)):
            changelog = m.group(1).strip("*_`'\"")
        lv = heading_level(line)
        if lv is not None and lv <= 2:
            m = SECTION_RE.match(t)
            if m:
                num = int(m.group(1))
                if num in sections:
                    problems.append(f"line {line.no}: section number {num} is used twice "
                                    f"(first at line {sections[num].line})")
                current = sections.setdefault(num, Section(num, line.no))
                mm = MILESTONE_RE.match(t)
                if mm:
                    ms = int(mm.group(1))
                    if ms in milestone_at:
                        problems.append(f"line {line.no}: milestone {ms} is used twice "
                                        f"(first at line {milestone_at[ms]})")
                    milestone_at.setdefault(ms, line.no)
                    current.milestone = ms
            else:
                current = None
            continue
        if current is None:
            if TASK_RE.match(t):
                problems.append(f"line {line.no}: task line under no numbered section "
                                f"('## N. Milestone M — …'), so no check sees it")
            continue
        if CHECKBOX_RE.match(t):
            current.has_checkbox = True
            m = TASK_RE.match(t)
            if m:
                state = m.group(1).lower()
                current.tasks.append(Task(m.group(2), state, line.no, current.number))
            else:
                current.bad_checkboxes.append(line.no)
        for m in CHECKPOINT_MARK_RE.finditer(t):
            current.checkpoints.add(int(m.group(1)))
    return Plan(sections, round_no, changelog, problems)


def task_ids(text: str) -> list[str]:
    return [m.group(2) for line in classify(text)
            if line.matchable and (m := TASK_RE.match(line.text))]


def parse_range(spec: str) -> set[int]:
    nums: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        m = re.fullmatch(r"(\d+)(?:\s*[-–]\s*(\d+))?", part)
        if not m:
            raise UsageError(f"bad --sections value: {spec!r} (use e.g. 6-12)")
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        if hi < lo:
            raise UsageError(f"bad --sections range: {part!r}")
        nums.update(range(lo, hi + 1))
    return nums


# --------------------------------------------------------------------------- review

@dataclass
class Review:
    blocked: list[str]
    stopped: bool
    checkpoints: set[int]       # "## Checkpoint N" with content
    commit_msgs: set[int]       # "### Milestone N" with content, under commit messages
    problems: list[str] = field(default_factory=list)   # P8


def parse_review(text: str) -> Review:
    problems: list[str] = []
    lines = classify(text, problems)

    blocked: list[str] = []
    for block in h2_blocks(lines, "Blocked"):
        for line in block:
            if line.matchable and (m := BLOCKED_RE.match(line.text)):
                blocked.append(m.group(1))

    stopped = any(line.matchable and line.text.startswith("- ")
                  for block in h2_blocks(lines, "Stopped") for line in block)

    checkpoints: set[int] = set()
    for i, line in enumerate(lines):
        if line.matchable and (m := re.match(r"^## Checkpoint (\d+)\b", line.text)):
            if has_content(span_after(lines, i, 2)):
                checkpoints.add(int(m.group(1)))

    commit_msgs: set[int] = set()
    for block in h2_blocks(lines, "Proposed commit messages"):
        for j, bl in enumerate(block):
            if bl.matchable and (m := re.match(r"^### Milestone (\d+)\b", bl.text)):
                if has_content(span_after(block, j, 3)):
                    commit_msgs.add(int(m.group(1)))
    return Review(blocked, stopped, checkpoints, commit_msgs,
                  [f"REVIEW.md: {p}" for p in problems])


# --------------------------------------------------------------------------- changelog

def find_changelog(root: Path, name: str) -> Path | None:
    want = Path(name).name.lower()
    try:
        for entry in os.listdir(root):
            if entry.lower() == want and (root / entry).is_file():
                return root / entry
    except OSError:
        return None
    return None


def built_entries(text: str) -> set[tuple[int, int]]:
    """(round, milestone) pairs that have a "Round R Milestone N built" entry line."""
    found: set[tuple[int, int]] = set()
    pat = re.compile(r"\bRound (\d+) Milestone (\d+) built\b", re.IGNORECASE)
    for line in classify(text):
        if line.matchable and ENTRY_START_RE.match(line.text):
            for m in pat.finditer(line.text):
                found.add((int(m.group(1)), int(m.group(2))))
    return found


# --------------------------------------------------------------------------- checks

def run_checks(plan: Plan, review: Review, sections: set[int] | None,
               root: Path, archive_ids: list[str]) -> list[tuple[str, str, str, str]]:
    """Return (status, id, name, detail) per check."""
    if sections is None:
        sections = {n for n, s in plan.sections.items() if s.milestone is not None or s.tasks}
    in_range = [plan.sections[n] for n in sorted(sections) if n in plan.sections]
    tasks = [t for s in in_range for t in s.tasks]
    by_id: dict[str, list[Task]] = {}
    for t in tasks:
        by_id.setdefault(t.id, []).append(t)

    milestones: dict[int, list[Task]] = {}
    checkpoint_of: dict[int, set[int]] = {}
    for s in in_range:
        if s.milestone is not None:
            milestones.setdefault(s.milestone, []).extend(s.tasks)
            checkpoint_of.setdefault(s.milestone, set()).update(s.checkpoints)
    finished = sorted(n for n, ts in milestones.items()
                      if ts and all(t.state in "x!" for t in ts))

    results = []

    def add(cid, name, problems, warn=False):
        if not problems:
            results.append(("PASS", cid, name, ""))
        else:
            results.append(("WARN" if warn else "FAIL", cid, name, "; ".join(problems)))

    # P0
    add("P0", "Tasks found", [] if tasks else
        ["no task lines in sections " + (fmt_range(sections) or "(none)")])

    # P1
    open_ = [t.id for t in tasks if t.state == " "]
    add("P1", "Tasks done", [f"{len(open_)} open: {', '.join(open_[:10])}"
                             + (" …" if len(open_) > 10 else "")] if open_ else [])

    # P2
    p2 = []
    for t in tasks:
        if t.state == "!":
            n = review.blocked.count(t.id)
            if n == 0:
                p2.append(f"{t.id} is [!] with no Blocked entry "
                          f"(under '## Blocked' in REVIEW.md: '- {t.id}: <reason>')")
            elif n > 1:
                p2.append(f"{t.id} has {n} Blocked entries")
    add("P2", "Blocked matches", p2)

    # P3 (warning only)
    p3 = []
    for bid in dict.fromkeys(review.blocked):
        ts = by_id.get(bid)
        if not ts:
            p3.append(f"Blocked entry {bid} names no task in range")
        elif all(t.state == "x" for t in ts):
            p3.append(f"Blocked entry {bid} names a done task")
    add("P3", "No stale Blocked", p3, warn=True)

    # P4
    counts: dict[str, int] = {}
    for tid in [t.id for t in tasks] + archive_ids:
        counts[tid] = counts.get(tid, 0) + 1
    dups = [tid for tid, n in counts.items() if n > 1]
    add("P4", "Unique IDs", [f"duplicate IDs: {', '.join(dups)}"] if dups else [])

    # P5
    add("P5", "Not stopped", ["REVIEW.md has a ## Stopped entry"] if review.stopped else [])

    # P6
    p6 = []
    if plan.round is None:
        p6.append("no 'Round: <n>' line in the plan (at the start of a line)")
    if plan.changelog is None:
        p6.append("no 'Changelog: <file>' or 'Changelog: none' line in the plan "
                  "(at the start of a line)")
    elif plan.changelog.lower() != "none":
        path = find_changelog(root, plan.changelog)
        if path is None:
            p6.append(f"changelog {plan.changelog} not found in {root}")
        elif plan.round is not None:
            entries = built_entries(path.read_text(encoding="utf-8", errors="replace"))
            built = [n for n in finished if any(t.state == "x" for t in milestones[n])]
            missing = [n for n in built if (plan.round, n) not in entries]
            if missing:
                p6.append("no entry line '" + "', '".join(
                    f"Round {plan.round} Milestone {n} built" for n in missing)
                    + f"' in {path.name}")
    add("P6", "Changelog", p6)

    # P7
    p7 = []
    for n in finished:
        for c in sorted(checkpoint_of.get(n, ())):
            if c not in review.checkpoints:
                p7.append(f"milestone {n} finished, no '## Checkpoint {c}' with content")
    add("P7", "Checkpoints", p7)

    # P8
    p8 = list(plan.problems) + list(review.problems)
    for s in in_range:
        for ln in s.bad_checkboxes:
            p8.append(f"line {ln}: checkbox is not a task line (- [ ] **ID** …)")
        if s.tasks and s.milestone is None:
            p8.append(f"section {s.number} has task lines but no milestone heading "
                      f"('## {s.number}. Milestone N — …', one milestone per section; "
                      f"if it lists human steps, drop the bold IDs)")
    add("P8", "Task format", p8)

    # P9
    missing = [str(n) for n in finished if n not in review.commit_msgs]
    add("P9", "Commit messages",
        [f"no '### Milestone N' with content under '## Proposed commit messages' "
         f"for finished milestone(s) {', '.join(missing)}"] if missing else [])

    return results


def fmt_range(nums: set[int]) -> str:
    if not nums:
        return ""
    s = sorted(nums)
    parts, start, prev = [], s[0], s[0]
    for n in s[1:] + [None]:
        if n is not None and n == prev + 1:
            prev = n
            continue
        parts.append(str(start) if start == prev else f"{start}-{prev}")
        if n is not None:
            start = prev = n
    return ",".join(parts)


# --------------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--plan", default="implem-plan.md")
    ap.add_argument("--review")
    ap.add_argument("--sections")
    ap.add_argument("--root")
    ap.add_argument("--archive", action="append", default=[])
    args = ap.parse_args(argv)

    try:
        plan_path = Path(args.plan)
        if not plan_path.is_file():
            raise UsageError(f"plan not found: {plan_path}")
        root = Path(args.root) if args.root else plan_path.resolve().parent
        if not root.is_dir():
            raise UsageError(f"root not found: {root}")
        review_path = Path(args.review) if args.review else root / "REVIEW.md"
        sections = parse_range(args.sections) if args.sections else None
        archive_ids: list[str] = []
        for a in args.archive:
            p = Path(a)
            if not p.is_file():
                raise UsageError(f"archive not found: {p}")
            archive_ids += task_ids(p.read_text(encoding="utf-8", errors="replace"))
    except UsageError as e:
        print(f"usage error: {e}", file=sys.stderr)
        return 2

    plan = parse_plan(plan_path.read_text(encoding="utf-8", errors="replace"))
    review_text = (review_path.read_text(encoding="utf-8", errors="replace")
                   if review_path.is_file() else "")
    review = parse_review(review_text)

    results = run_checks(plan, review, sections, root, archive_ids)
    fails = 0
    for status, cid, name, detail in results:
        if status == "PASS":
            print(f"PASS {cid} {name}")
        else:
            print(f"{status} {cid} {name}: {detail}")
            if status == "FAIL":
                fails += 1
    if fails:
        print(f"RESULT: {fails} FAIL, 0 PENDING")
        return 1
    print(SUCCESS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
