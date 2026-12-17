#!/usr/bin/env python3
"""Definition-of-done verifier for this repo.

The plan-to-build implem-plan stage copies this file to scripts/verify.py and fills
in the constants below; task T1.n (milestone 1) fills in the checks. A run is done
only when a full run of this script ends with SUCCESS.

Usage:
    python3 scripts/verify.py            run every check
    python3 scripts/verify.py --only V3,V5
                                         run a subset; never prints SUCCESS
    python3 scripts/verify.py --through N
                                         phase-gated mode: every check, with the
                                         plan-state check limited to milestones 1..N
    python3 scripts/verify.py --list     print the check IDs and names

Output: one line per check, "PASS <id> <name>", "FAIL <id> <name>: <detail>" or
"PENDING <id> <name>". The last line is SUCCESS when every check of a full run
passes, otherwise "RESULT: <n> FAIL, <m> PENDING". With --through N the last line
of a passing run is "<SUCCESS> — PHASE N" instead, never the bare SUCCESS: only a
full run over every milestone proves the build is finished.
Exit codes: 0 all pass, 1 any FAIL or PENDING, 2 usage error.
A Node repo can wrap it (npm run verify); the output contract doesn't change.

Writing a check: a function that returns None to pass, raises Fail(detail) to fail,
or raises Pending() while it isn't written yet. Run commands with run(), which
works in the repo root and stops at the check's time limit. Register each check in
CHECKS, in the order they should run. Add checks; never weaken or remove one.

Time limits: each check gets CHECK_TIMEOUT seconds, cut short to whatever is left
of TOTAL_TIMEOUT, the budget for the whole run. A timeout is a FAIL, and once the
budget is spent every remaining check fails with "budget spent". If the suite gets
slow, raise TOTAL_TIMEOUT here, up to 540: Claude runs this script through its Bash
tool, whose limit is 600 s. Preflight registers the Bash timeout and the Stop hook for
that cap, so raising it needs no other change. Past 540, split the slow suite.
Python 3.8+.
"""

from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

# ---------------------------------------------------------------- filled in once
# Keep these plain literals: the Stop hook (fallback mode) reads them with a regex.
SUCCESS = "<SUCCESS STRING>"   # the exact string in the /goal line
SECTIONS = "6-K"               # implem-plan sections holding the milestones
TOTAL_TIMEOUT = 480            # seconds for the whole run; at most 540 (see below)
CHECK_TIMEOUT = 300            # seconds per check, before the budget cut
# -------------------------------------------------------------------------------

MAX_BASH_TIMEOUT = 600   # the Bash tool's maximum, in seconds
PHASE_SEP = " — PHASE "  # --through N ends with SUCCESS + PHASE_SEP + N
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


class Fail(Exception):
    """Raise with a one-line detail to fail a check."""


class Pending(Exception):
    """Raise while a check isn't written yet. A PENDING check never passes a run."""


_deadline = float("inf")
_sections = SECTIONS     # what V1 checks; --through N narrows it to milestones 1..N


def run(cmd, **kwargs) -> subprocess.CompletedProcess:
    """Run a command (list, or str for the shell) in the repo root, within the time
    the current check has left. Returns the CompletedProcess (text, output captured);
    raises Fail if it times out."""
    left = _deadline - time.monotonic()
    if left <= 0:
        raise Fail("timed out")
    # Own process group, so a timeout kills the command's children too (a shell
    # command's children would otherwise keep running and hold the output pipes).
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, shell=isinstance(cmd, str), start_new_session=True,
                            **kwargs)
    try:
        out, err = proc.communicate(timeout=left)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        proc.communicate()
        raise Fail(f"timed out: {cmd if isinstance(cmd, str) else ' '.join(map(str, cmd))}")
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err)


def tail(proc: subprocess.CompletedProcess, n: int = 300) -> str:
    """The last n characters of a command's output, on one line, for a Fail detail."""
    text = (proc.stdout or "") + (proc.stderr or "")
    return " ".join(text.split())[-n:] or f"exit {proc.returncode}"


# ---------------------------------------------------------------- checks

def check_plan_state() -> None:
    """V1: the repo's own copy of check_plan_state.py, beside this file.

    From round 2 on, implem-plan-archive.md holds the earlier rounds; it's passed as
    --archive when it exists, so a new task ID can't repeat an archived one (P4).
    """
    args = [sys.executable, str(HERE / "check_plan_state.py"),
            "--plan", str(ROOT / "implem-plan.md"), "--sections", _sections]
    archive = ROOT / "implem-plan-archive.md"
    if archive.is_file():
        args += ["--archive", str(archive)]
    proc = run(args)
    lines = (proc.stdout or "").strip().splitlines()
    if proc.returncode == 0 and lines and lines[-1] == "PLAN STATE: OK":
        return
    fails = [ln[len("FAIL "):] for ln in lines if ln.startswith("FAIL ")]
    if proc.returncode == 1 and fails:
        raise Fail("; ".join(fails))
    raise Fail(f"check_plan_state.py exit {proc.returncode}: {tail(proc)}")


def check_tests() -> None:
    """V2: T1.n replaces this with the project's test command, for example:
        proc = run("<test cmd>")
        if proc.returncode != 0:
            raise Fail(tail(proc))
    """
    raise Pending()


CHECKS = [
    ("V1", "Plan state", check_plan_state),
    ("V2", "Tests pass", check_tests),
]
# ---------------------------------------------------------------- end of checks

MILESTONE_HEADING_RE = re.compile(r"^## (\d+)\. Milestone (\d+)\b", re.M)


def phase_sections(n: int) -> str:
    """The sections of SECTIONS that hold milestones 1..n, as a comma list for
    check_plan_state.py. Raises ValueError when milestone n isn't in SECTIONS."""
    in_range = set()
    for part in SECTIONS.split(","):
        a, _, b = part.strip().partition("-")
        in_range.update(range(int(a), int(b or a) + 1))
    text = (ROOT / "implem-plan.md").read_text(encoding="utf-8", errors="replace")
    found = {int(s): int(m) for s, m in MILESTONE_HEADING_RE.findall(text) if int(s) in in_range}
    if n < 1 or n not in found.values():
        raise ValueError(f"no '## <section>. Milestone {n}' heading in sections {SECTIONS}")
    return ",".join(str(s) for s in sorted(found) if found[s] <= n)


def _run_one(fn, limit: float) -> tuple[str, str]:
    """Run one check in a thread so a check that hangs still ends at its limit."""
    global _deadline
    _deadline = time.monotonic() + limit
    outcome: list[tuple[str, str]] = []

    def target():
        try:
            fn()
            outcome.append(("PASS", ""))
        except Fail as e:
            outcome.append(("FAIL", str(e) or "failed"))
        except Pending:
            outcome.append(("PENDING", ""))
        except Exception as e:  # a bug in a check is a failure, not a crash
            outcome.append(("FAIL", f"{type(e).__name__}: {e}"))

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(limit + 1)
    if not outcome:
        return "FAIL", f"timed out after {limit:.0f}s"
    return outcome[0]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run the definition-of-done checks.")
    ap.add_argument("--only", help="comma-separated check IDs, e.g. V3,V5")
    ap.add_argument("--list", action="store_true", help="list the checks and exit")
    ap.add_argument("--through", type=int, metavar="N",
                    help="phase-gated mode: plan state for milestones 1..N only")
    args = ap.parse_args(argv)

    if TOTAL_TIMEOUT + 60 > MAX_BASH_TIMEOUT:
        print(f"usage error: TOTAL_TIMEOUT {TOTAL_TIMEOUT} is above "
              f"{MAX_BASH_TIMEOUT - 60}; the Bash tool can't wait that long", file=sys.stderr)
        return 2

    if args.list:
        for cid, name, _ in CHECKS:
            print(f"{cid} {name}")
        return 0

    global _sections
    if args.through is not None:
        if args.only:
            print("usage error: --through and --only can't be combined", file=sys.stderr)
            return 2
        try:
            _sections = phase_sections(args.through)
        except (OSError, ValueError) as e:
            print(f"usage error: --through {args.through}: {e}", file=sys.stderr)
            return 2

    selected = CHECKS
    if args.only:
        want = [s.strip() for s in args.only.split(",") if s.strip()]
        known = {cid for cid, _, _ in CHECKS}
        unknown = [w for w in want if w not in known]
        if unknown or not want:
            print(f"usage error: unknown check ID(s): {', '.join(unknown) or '(none)'}",
                  file=sys.stderr)
            return 2
        selected = [c for c in CHECKS if c[0] in want]

    budget_end = time.monotonic() + TOTAL_TIMEOUT
    fails = pending = 0
    for cid, name, fn in selected:
        left = budget_end - time.monotonic()
        if left <= 0:
            status, detail = "FAIL", "budget spent"
        else:
            status, detail = _run_one(fn, min(CHECK_TIMEOUT, left))
        if status == "PASS":
            print(f"PASS {cid} {name}", flush=True)
        elif status == "PENDING":
            pending += 1
            print(f"PENDING {cid} {name}", flush=True)
        else:
            fails += 1
            print(f"FAIL {cid} {name}: {detail}", flush=True)

    if fails or pending:
        print(f"RESULT: {fails} FAIL, {pending} PENDING", flush=True)
        return 1
    if args.only:
        print(f"RESULT: 0 FAIL, 0 PENDING (subset {args.only}; only a full run "
              f"prints the success string)", flush=True)
        return 0
    if args.through is not None:
        print(f"{SUCCESS}{PHASE_SEP}{args.through}", flush=True)
        return 0
    print(SUCCESS, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
