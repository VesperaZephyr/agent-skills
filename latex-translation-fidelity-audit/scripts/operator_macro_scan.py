#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan a LaTeX translation for wrong operator-macro usage (e.g. \\operatorname{Fr}/\\operatorname{N}).

Usage:
    python operator_macro_scan.py <dir_or_file> [glob=*.tex]
"""
import argparse
import glob
import os
import re
import sys

ERROR_PATTERNS = [r"\\operatorname\{(Fr|N)\}"]
SKIP = ("_scratch", "backup", ".bak")


def iter_files(target: str, g: str):
    if os.path.isdir(target):
        for f in sorted(glob.glob(os.path.join(target, "**", g), recursive=True)):
            if any(s in f for s in SKIP):
                continue
            yield f
    else:
        yield target


def scan_target(target: str, g: str = "*.tex"):
    inventory = {}
    errors = []
    for f in iter_files(target, g):
        with open(f, encoding="utf-8", errors="replace") as fh:
            txt = fh.read()
        for m in re.finditer(r"\\operatorname\{([A-Za-z]+)\}", txt):
            inventory[m.group(1)] = inventory.get(m.group(1), 0) + 1
        for pat in ERROR_PATTERNS:
            for m in re.finditer(pat, txt):
                ln = txt[: m.start()].count("\n") + 1
                errors.append((f, ln, m.group(0)))
    return inventory, errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="Directory or .tex file to scan")
    parser.add_argument("glob_pat", nargs="?", default="*.tex", help="Filename glob (default: *.tex)")
    args = parser.parse_args(argv)

    inventory, errors = scan_target(args.target, args.glob_pat)
    print("=== \\operatorname{X} inventory (all files) ===")
    for name, c in sorted(inventory.items(), key=lambda kv: -kv[1]):
        flag = "  <-- WRONG (use project macro)" if name in ("Fr", "N") else ""
        print("  %-6s %4d%s" % (name, c, flag))
    print("\n=== ERROR-PATTERN hits (\\operatorname{Fr}/\\operatorname{N}) ===")
    if errors:
        for f, ln, s in errors:
            print("  %s:%d: %s" % (f, ln, s))
    else:
        print("  none  ->  OK")
    print("\nERROR-PATTERN operator macros found: %d" % len(errors))
    if not errors:
        print("OK: no hand-written \\operatorname{Fr}/\\operatorname{N} (use \\Frob/\\Nm).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
