#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Close up spaced hyphens inside \\text{...} compound words (OCR artifact).

    \\text{ are of the Hilbert - Schmidt type }  ->  \\text{ are of the Hilbert-Schmidt type }

Always verify the closed form against the original book PDF first.
Skips unescaped `%` comments, handles multiple ` - ` occurrences inside the same
`\\text{...}`, preserves each file's original line endings (LF or CRLF), and
creates backups before writing when `--apply` is passed.

Usage:
    python fix_hyphen_spacing.py [chapters_dir] [--apply]
"""
import argparse
import datetime
import os
import re
import shutil
import sys
from pathlib import Path

TEXT_CMD_RE = re.compile(r"\\text\{([^{}]*)\}")


def find_comment_start(line: str) -> int:
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "\\":
            i += 2
            continue
        if line[i] == "%":
            return i
        i += 1
    return -1


def fix_text(text: str):
    """Close spaced hyphens inside `\\text{...}` outside comments.

    Returns (new_text, total_replacements, matched_snippets).
    """
    out_lines = []
    total = 0
    snippets = []

    def repl(m):
        nonlocal total
        inner = m.group(1)
        if " - " not in inner:
            return m.group(0)
        fixed_inner, count = re.subn(r" - ", "-", inner)
        if count:
            total += count
            snippets.append(m.group(0))
        return r"\text{" + fixed_inner + "}"

    for line in text.splitlines(keepends=True):
        cut = find_comment_start(line)
        if cut >= 0:
            code, comment = line[:cut], line[cut:]
        else:
            code, comment = line, ""
        if " - " in code and r"\text{" in code:
            code = TEXT_CMD_RE.sub(repl, code)
        out_lines.append(code + comment)
    return "".join(out_lines), total, snippets


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "chapters",
        nargs="?",
        default="chapters",
        help="Directory containing .tex files (default: chapters)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write fixes in place (creates backup first); omit for dry-run",
    )
    args = parser.parse_args(argv)

    chapters_dir = Path(args.chapters)
    if not chapters_dir.is_dir():
        parser.error(f"not a directory: {chapters_dir}")

    root = chapters_dir.resolve().parent
    bk = (
        root
        / "archive"
        / "chapters_backup"
        / (datetime.date.today().isoformat() + "_before_hyphen_fix")
    )

    total = 0
    for path in sorted(chapters_dir.glob("*.tex")):
        raw = path.read_bytes()
        if b" - " not in raw:
            continue
        had_bom = raw.startswith(b"\xef\xbb\xbf")
        text = raw.decode("utf-8-sig")
        new_text, n, snippets = fix_text(text)
        if n == 0:
            continue
        for snip in snippets:
            print(f"  {path.name:<16s} {snip}")
        if args.apply:
            bk.mkdir(parents=True, exist_ok=True)
            dst = bk / path.name
            if not dst.exists():
                shutil.copy2(path, dst)
            out_bytes = (b"\xef\xbb\xbf" if had_bom else b"") + new_text.encode("utf-8")
            path.write_bytes(out_bytes)
            print(f"{path.name:<16s} fixed {n} (backup: {bk})")
        else:
            print(f"{path.name:<16s} would fix {n}  [dry run]")
        total += n

    suffix = "" if args.apply else "  (dry run — pass --apply to write)"
    print(f"TOTAL {total}{suffix}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
