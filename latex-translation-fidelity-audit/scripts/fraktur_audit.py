#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare fraktur-letter usage between the original and the translation (whole-book).

Usage:
    python fraktur_audit.py <orig.md|orig.tex> <trans_dir_or_file>
"""
import argparse
import glob
import os
import re
import sys

PAT = re.compile(r"\\mathfrak\{([A-Za-z])\}")
SKIP = ("_scratch", "backup", ".bak")


def load(path: str) -> str:
    if os.path.isdir(path):
        parts = []
        for f in sorted(glob.glob(os.path.join(path, "**", "*.tex"), recursive=True)):
            if any(s in f for s in SKIP):
                continue
            with open(f, encoding="utf-8", errors="replace") as fh:
                parts.append(fh.read())
        return "\n".join(parts)
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def counts(text: str) -> dict:
    d = {}
    for m in PAT.finditer(text):
        d[m.group(1)] = d.get(m.group(1), 0) + 1
    return d


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("orig", help="Original .md/.tex file or directory")
    parser.add_argument("trans", help="Translation project directory or .tex file")
    args = parser.parse_args(argv)

    o = counts(load(args.orig))
    t = counts(load(args.trans))
    print("letter | orig | trans")
    print("-------+------+------")
    for L in sorted(set(o) | set(t)):
        print("   %s   |  %4d |  %4d" % (L, o.get(L, 0), t.get(L, 0)))
    only_o = {L: o[L] for L in o if L not in t}
    only_t = {L: t[L] for L in t if L not in o}
    print("\n-- only in original  (usually OCR artifact; verify) --", only_o)
    print("-- only in translation (real gap if high count) --------", only_t)
    print("\nNOTE: a single-occurrence 'only-original' letter is almost always an OCR")
    print("misread (\\mathfrak{K} -> \\Re(s)). Check context before flagging.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
