#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Find untranslated English structural words in a Chinese LaTeX translation.

Usage:
    python residual_english_scan.py <dir_or_file> [glob=*.tex]
"""
import argparse
import glob
import os
import re
import sys

WORDS = re.compile(
    r"\b(Theorem|Lemma|Proof|Remark|Corollary|Proposition|Definition|Example|"
    r"Exercise|Chapter|Section|Appendix|Note|Claim|Fact)\b"
)
SKIP = ("_scratch", "backup", ".bak")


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


def iter_files(target: str, g: str):
    if os.path.isdir(target):
        for f in sorted(glob.glob(os.path.join(target, "**", g), recursive=True)):
            if any(s in f for s in SKIP):
                continue
            yield f
    else:
        yield target


def scan_target(target: str, g: str = "*.tex"):
    hits = []
    for f in iter_files(target, g):
        with open(f, encoding="utf-8", errors="replace") as fh:
            txt = fh.read()
        txt = re.sub(
            r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}", "", txt, flags=re.S
        )
        txt = re.sub(r"\\erratum\{.*?\}", "", txt, flags=re.S)
        for i, line in enumerate(txt.splitlines(), 1):
            if line.lstrip().startswith("%"):
                continue
            cut = find_comment_start(line)
            code = line[:cut] if cut >= 0 else line
            if WORDS.search(code):
                if re.search(r"\\bibitem", code):
                    continue
                code_noe = re.sub(r"\\emph\{[^{}]*\}", "", code)
                if WORDS.search(code_noe) is None:
                    continue
                if re.search(r"\\noindent", code) and re.search(
                    r"\\emph\{|ISBN|pp\.|Springer|Soc\.", code
                ):
                    continue
                hits.append((f, i, line.strip()[:120]))
    return hits


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="Directory or .tex file to scan")
    parser.add_argument("glob_pat", nargs="?", default="*.tex", help="Filename glob (default: *.tex)")
    args = parser.parse_args(argv)

    hits = scan_target(args.target, args.glob_pat)
    for f, i, text in hits:
        print(f"{f}:{i}: {text}")
    print(
        "\nCandidate untranslated-prose lines (comments/bib/erratum/ref-titles excluded): %d"
        % len(hits)
    )
    if not hits:
        print("OK: no stray English structural words in the body.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
