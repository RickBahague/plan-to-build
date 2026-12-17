#!/usr/bin/env python3
"""Stop hook that stands in for /goal where it isn't available (fallback mode only).

Usage (registered by preflight in the repo's .claude/settings.local.json):
    stop_hook.py --verify "<verify cmd>" --hook-timeout <the hook's own timeout>
                 [--verify-file scripts/verify.py] [--plan implem-plan.md]
                 [--review REVIEW.md] [--cap N] [--grace 60]

Works in the repo root: $CLAUDE_PROJECT_DIR if set, otherwise the current folder.
It doesn't read the hook's JSON input. Each time Claude tries to end its turn:

1. No .goal-running: exit 0 (allow the stop).
2. REVIEW.md has a "## Stopped" entry: delete .goal-running, exit 0.
3. Read SUCCESS and TOTAL_TIMEOUT from --verify-file (by regex, without importing it).
   If TOTAL_TIMEOUT + grace + 60 is above --hook-timeout, Claude Code would kill this
   hook before the verifier finished: allow the stop, keep .goal-running, and report
   TIMEOUT MISMATCH so the human re-registers the hook.
   Otherwise run the verifier for up to TOTAL_TIMEOUT + grace seconds. If it exits 0
   and its last line is SUCCESS, or "SUCCESS — PHASE N" (phase-gated mode, where the
   registered --verify command carries --through N), delete .goal-running and exit 0. A missing verifier,
   unreadable constants or a timeout count as not passing.
4. Add 1 to the count stored in .goal-running (empty or unreadable = 0). If the count
   is above the cap, allow the stop, keep .goal-running and report RUN CAP REACHED.
   The cap is --cap, or else 3 x the plan's task lines (at least 40), counted each
   time so it grows with the plan.
5. Otherwise exit 2: stderr gets the verifier's FAIL and PENDING lines and
   "Continue with the first unchecked task in implem-plan.md."

Exit codes are the hook's: 0 allows the stop, 2 blocks it (stderr goes to Claude).
Messages for the human (TIMEOUT MISMATCH, RUN CAP REACHED) go to stdout as JSON
{"systemMessage": ...} and to stderr. A usage error exits 1, which Claude Code shows
but doesn't block on, so the hook fails open: preflight runs it once by hand.

Only this hook deletes .goal-running in fallback mode; guard_sentinel.py blocks
Claude's tool calls that touch it.

It deliberately ignores the hook input's "stop_hook_active" flag: re-blocking a stop
is the point of the fallback, and the cap bounds the loop. Don't add the usual check.
Python 3.8+.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

SENTINEL = ".goal-running"
DEFAULT_GRACE = 60
MIN_CAP = 40
CAP_PER_TASK = 3
PHASE_SEP = " — PHASE "  # verify.py --through N ends with SUCCESS + PHASE_SEP + N

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # no __pycache__ in the repo's scripts/
try:  # the repo's copy, beside this file
    import check_plan_state as cps
except ImportError:  # pragma: no cover - verifier's V1 fails in that case anyway
    cps = None


def tell_human(message: str) -> None:
    print(json.dumps({"systemMessage": message}))
    print(message, file=sys.stderr)


def read_constants(verify_file: Path) -> tuple[str | None, float | None]:
    try:
        src = verify_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None, None
    # Only a plain literal, optionally followed by a comment. "8 * 60" or an
    # annotation reads as unreadable (and Claude is told), never as a wrong number.
    m = re.search(r'^SUCCESS\s*=\s*(["\'])(.*?)\1\s*(?:#.*)?$', src, re.M)
    t = re.search(r"^TOTAL_TIMEOUT\s*=\s*(\d+(?:\.\d+)?)\s*(?:#.*)?$", src, re.M)
    return (m.group(2) if m else None), (float(t.group(1)) if t else None)


def stopped(review: Path) -> bool:
    if cps is None or not review.is_file():
        return False
    return cps.parse_review(review.read_text(encoding="utf-8", errors="replace")).stopped


def task_count(plan: Path) -> int:
    if cps is None or not plan.is_file():
        return 0
    return len(cps.task_ids(plan.read_text(encoding="utf-8", errors="replace")))


def read_count(sentinel: Path) -> int:
    try:
        return int(sentinel.read_text().strip() or 0)
    except (OSError, ValueError):
        return 0


def run_verifier(cmd: str, root: Path, timeout: float) -> subprocess.CompletedProcess:
    """Run the verifier through the shell in its own process group, so a timeout
    kills the verifier and its children, not just the shell."""
    proc = subprocess.Popen(cmd, shell=True, cwd=root, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        proc.communicate()
        raise
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Stop-hook fallback for /goal.")
    ap.add_argument("--verify", required=True, help="the verifier command, run in the repo root")
    ap.add_argument("--hook-timeout", required=True, type=float,
                    help="the 'timeout' this hook has in settings.json, in seconds")
    ap.add_argument("--verify-file", default="scripts/verify.py")
    ap.add_argument("--plan", default="implem-plan.md")
    ap.add_argument("--review", default="REVIEW.md")
    ap.add_argument("--cap", type=int)
    ap.add_argument("--grace", type=float, default=DEFAULT_GRACE)
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return 1  # fail open: a broken registration must not trap the session

    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    sentinel = root / SENTINEL

    # 1. No run in progress.
    if not sentinel.exists():
        return 0

    # 2. Stopped by Claude for a cause outside the code (the human reviews it).
    if stopped(root / args.review):
        sentinel.unlink(missing_ok=True)
        return 0

    # 3. Run the verifier.
    success, total = read_constants(root / args.verify_file)
    lines: list[str] = []
    if total is not None and total + args.grace + 60 > args.hook_timeout:
        tell_human(f"TIMEOUT MISMATCH: TOTAL_TIMEOUT {total:g} in {args.verify_file} needs a "
                   f"hook timeout of at least {total + args.grace + 60:g} s, but the hook "
                   f"is registered with {args.hook_timeout:g} s. The run was allowed to stop "
                   f"and {SENTINEL} was kept; re-register the hook, then resume.")
        return 0
    if success is None or total is None:
        lines = [f"FAIL stop-hook: can't read SUCCESS and TOTAL_TIMEOUT from {args.verify_file} "
                 f"(each must be a plain literal: SUCCESS = \"...\", TOTAL_TIMEOUT = 480)"]
    else:
        try:
            proc = run_verifier(args.verify, root, total + args.grace)
            out = (proc.stdout or "").strip().splitlines()
            last = out[-1].strip() if out else ""
            if proc.returncode == 0 and (last == success or last.startswith(success + PHASE_SEP)):
                sentinel.unlink(missing_ok=True)
                return 0
            lines = [ln for ln in out if ln.startswith(("FAIL ", "PENDING "))]
            if not lines:
                lines = [f"FAIL stop-hook: verifier exit {proc.returncode}: "
                         + " ".join(((proc.stdout or "") + (proc.stderr or "")).split())[-300:]]
        except subprocess.TimeoutExpired:
            lines = [f"FAIL stop-hook: verifier timed out after {total + args.grace:g} s"]

    # 4. Count the continuation; allow the stop past the cap.
    count = read_count(sentinel) + 1
    try:
        sentinel.write_text(f"{count}\n")
    except OSError:
        pass
    cap = args.cap if args.cap is not None else max(MIN_CAP, CAP_PER_TASK * task_count(root / args.plan))
    if count > cap:
        tell_human(f"RUN CAP REACHED: the Stop hook sent Claude back {count - 1} times "
                   f"(cap {cap}) and the verifier still doesn't pass. {SENTINEL} was kept; "
                   f"review REVIEW.md and the verifier output before resuming.")
        return 0

    # 5. Send Claude back to work.
    print("\n".join(lines + ["Continue with the first unchecked task in implem-plan.md."]),
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
