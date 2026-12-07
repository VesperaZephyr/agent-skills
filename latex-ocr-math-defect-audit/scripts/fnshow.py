#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Print the full text of selected footnotes by file and 1-based line number.

Usage:
    python fnshow.py chapters/ch01.tex:38 chapters/ch02.tex:161
    python fnshow.py ch01:38 ch02:161 --chapters-dir chapters
"""
import argparse
import os
import sys

BS = chr(92)


def find_footnotes(text: str):
    needle = BS + "footnote{"
    out = []
    k = 0
    while True:
        p = text.find(needle, k)
        if p < 0:
            break
        i = p + len(needle)
        depth = 1
        j = i
        while j < len(text) and depth:
            c = text[j]
            if c == BS:
                j += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            j += 1
        out.append((text[:p].count("\n") + 1, text[i : j - 1]))
        k = j
    return out


def resolve_target(spec: str, chapters_dir: str):
    path_part, ln_part = spec.rsplit(":", 1)
    ln = int(ln_part)
    if os.path.isfile(path_part):
        return path_part, ln
    candidate = os.path.join(chapters_dir, path_part if path_part.endswith(".tex") else f"{path_part}.tex")
    return candidate, ln


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "targets",
        nargs="+",
        help="One or more <file>:<line> or <ch-stem>:<line> specifications",
    )
    parser.add_argument(
        "--chapters-dir",
        default="chapters",
        help="Fallback directory when a bare chapter stem like ch01:38 is given (default: chapters)",
    )
    args = parser.parse_args(argv)

    missing = 0
    for spec in args.targets:
        path, ln = resolve_target(spec, args.chapters_dir)
        print("=" * 78)
        if not os.path.isfile(path):
            print(f"{spec}  FILE NOT FOUND ({path})")
            missing += 1
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        for lno, body in find_footnotes(text):
            if lno == ln:
                print(f"{path}:{ln}")
                print(body)
                break
        else:
            print(f"{path}:{ln}  NOT FOUND")
            missing += 1
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
