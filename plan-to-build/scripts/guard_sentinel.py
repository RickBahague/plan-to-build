#!/usr/bin/env python3
"""PreToolUse hook on Bash, Edit and Write (fallback mode only, with stop_hook.py).

While .goal-running exists in the repo root, blocks any tool call that touches it, so
only the Stop hook can end the run:
  - Bash: any command whose text contains ".goal-running";
  - Edit, Write, MultiEdit, NotebookEdit: a file_path (or notebook_path) that resolves
    to <root>/.goal-running. Relative paths resolve against the call's cwd, else the root.
When the sentinel doesn't exist, everything is allowed, so the run may create it.

Reads the hook's JSON from stdin (tool_name, tool_input, cwd). The repo root is
$CLAUDE_PROJECT_DIR if set, otherwise the current folder.
Exit codes are the hook's: 0 allows the call, 2 blocks it (the reason goes to Claude
on stderr). Bad input exits 1, which Claude Code shows but doesn't block on.

Matching ignores case, since macOS file systems usually do. Python 3.8+.
Best effort: a command that builds the name at run time gets past it. The human's
check of ## Stopped entries and of a leftover sentinel is the backstop.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SENTINEL = ".goal-running"
FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
REASON = (f"{SENTINEL} is managed by the Stop hook during this run: don't create, change "
          f"or delete it. Keep working on the first unchecked task in implem-plan.md; the "
          f"hook ends the run when the verifier passes.")


def main() -> int:
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    sentinel = root / SENTINEL
    try:
        data = json.load(sys.stdin)
        tool = data.get("tool_name", "")
        tool_input = data.get("tool_input") or {}
    except (ValueError, AttributeError) as e:
        print(f"guard_sentinel.py: can't read hook input: {e}", file=sys.stderr)
        return 1

    if not sentinel.exists():
        return 0

    if tool == "Bash":
        if SENTINEL in str(tool_input.get("command", "")).lower():  # APFS ignores case
            print(REASON, file=sys.stderr)
            return 2
        return 0

    if tool in FILE_TOOLS:
        raw = tool_input.get("file_path") or tool_input.get("notebook_path")
        if raw:
            path = Path(raw).expanduser()
            if not path.is_absolute():
                path = Path(data.get("cwd") or root) / path
            if str(path.resolve()).lower() == str(sentinel).lower():
                print(REASON, file=sys.stderr)
                return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
