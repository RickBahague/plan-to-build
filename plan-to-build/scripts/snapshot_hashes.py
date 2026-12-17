#!/usr/bin/env python3
"""Protect sibling repos that a build reads but must not change.

Usage:
    snapshot_hashes.py snapshot <dir>... [--out .sibling-hashes.json] [--exclude NAME]...
    snapshot_hashes.py check [--in .sibling-hashes.json]

snapshot records the SHA-256 of every file under each directory, keyed by its path
relative to that directory. It skips .DS_Store and any folder named .git,
__pycache__, node_modules, .venv, venv, .tox, .pytest_cache, .mypy_cache or
.ruff_cache, plus each --exclude NAME (a file or folder name, at any depth). The
excludes are stored in the snapshot, so check skips the same names.

The snapshot holds absolute paths, so it's valid only on the machine that took it:
keep .sibling-hashes.json out of git.
Symlinks aren't followed: a link is recorded by its target path.

check compares the directories with the snapshot and prints one line per check:
"FAIL H1 siblings unchanged: <added|removed|changed> <dir>/<path>" for each
difference (or "... missing <dir>" for a directory that's gone), or
"PASS H1 siblings unchanged". The last line is "SIBLINGS: UNCHANGED" when nothing
changed, otherwise "RESULT: <n> FAIL, 0 PENDING".

Exit codes: 0 unchanged (or snapshot written), 1 changes found, 2 usage error
(bad arguments, a directory or snapshot file not found, an unreadable snapshot).
Python 3.8+, standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

SUCCESS = "SIBLINGS: UNCHANGED"
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".tox",
             ".pytest_cache", ".mypy_cache", ".ruff_cache"}
SKIP_FILES = {".DS_Store"}
DEFAULT_FILE = ".sibling-hashes.json"


def digest(path: Path) -> str:
    if path.is_symlink():
        return "link:" + os.readlink(path)
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_tree(root: Path, exclude: frozenset[str] = frozenset()) -> dict[str, str]:
    out: dict[str, str] = {}
    skip_dirs = SKIP_DIRS | exclude
    skip_files = SKIP_FILES | exclude
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        here = Path(dirpath)
        keep = []
        for d in sorted(dirnames):
            if d in skip_dirs:
                continue
            if (here / d).is_symlink():  # record the link, don't descend
                out[(here / d).relative_to(root).as_posix()] = digest(here / d)
                continue
            keep.append(d)
        dirnames[:] = keep
        for name in sorted(filenames):
            if name in skip_files:
                continue
            p = here / name
            out[p.relative_to(root).as_posix()] = digest(p)
    return out


def cmd_snapshot(dirs: list[str], out: str, exclude: list[str]) -> int:
    excl = frozenset(exclude)
    data: dict[str, dict[str, str]] = {}
    for d in dirs:
        p = Path(d).expanduser().resolve()
        if not p.is_dir():
            print(f"usage error: not a directory: {d}", file=sys.stderr)
            return 2
        data[str(p)] = hash_tree(p, excl)
    Path(out).write_text(json.dumps({"version": 1, "exclude": sorted(excl), "dirs": data},
                                    indent=1, sort_keys=True) + "\n")
    total = sum(len(v) for v in data.values())
    print(f"snapshot: {total} files in {len(data)} director{'y' if len(data) == 1 else 'ies'} -> {out}")
    return 0


def cmd_check(src: str) -> int:
    try:
        snap = json.loads(Path(src).read_text())
        data = snap["dirs"]
        excl = frozenset(snap.get("exclude", []))
        assert isinstance(data, dict)
    except FileNotFoundError:
        print(f"usage error: snapshot not found: {src}", file=sys.stderr)
        return 2
    except (ValueError, KeyError, TypeError, AssertionError) as e:
        print(f"usage error: unreadable snapshot {src}: {e}", file=sys.stderr)
        return 2

    problems: list[str] = []
    for d, before in sorted(data.items()):
        p = Path(d)
        if not p.is_dir():
            problems.append(f"missing {d}")
            continue
        after = hash_tree(p, excl)
        for rel in sorted(set(before) | set(after)):
            if rel not in after:
                problems.append(f"removed {d}/{rel}")
            elif rel not in before:
                problems.append(f"added {d}/{rel}")
            elif before[rel] != after[rel]:
                problems.append(f"changed {d}/{rel}")

    if not problems:
        print("PASS H1 siblings unchanged")
        print(SUCCESS)
        return 0
    for prob in problems:
        print(f"FAIL H1 siblings unchanged: {prob}")
    print(f"RESULT: {len(problems)} FAIL, 0 PENDING")
    return 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Snapshot and check sibling-repo hashes.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("dirs", nargs="+")
    s.add_argument("--out", default=DEFAULT_FILE)
    s.add_argument("--exclude", action="append", default=[], metavar="NAME")
    c = sub.add_parser("check")
    c.add_argument("--in", dest="src", default=DEFAULT_FILE)
    args = ap.parse_args(argv)
    if args.cmd == "snapshot":
        return cmd_snapshot(args.dirs, args.out, args.exclude)
    return cmd_check(args.src)


if __name__ == "__main__":
    sys.exit(main())
