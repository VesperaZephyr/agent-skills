#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Print +-window chars around every regex match in a file (verify OCR artifacts).

Usage:
    python show_context.py <file> <regex> [window=120]
"""
import argparse
import re
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="Path to text/TeX/Markdown file")
    parser.add_argument("regex", help="Regular expression to search")
    parser.add_argument("window", nargs="?", type=int, default=120, help="Context radius in chars")
    args = parser.parse_args(argv)

    with open(args.file, encoding="utf-8", errors="replace") as fh:
        txt = fh.read()
    n = 0
    for m in re.finditer(args.regex, txt):
        s = max(0, m.start() - args.window)
        e = min(len(txt), m.end() + args.window)
        print("..." + txt[s:e].replace("\n", " ") + "...")
        print("-" * 80)
        n += 1
    print("matches:", n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
