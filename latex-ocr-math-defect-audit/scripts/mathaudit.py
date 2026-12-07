#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan LaTeX files for OCR-inherited math defects (inline AND display, comment-safe).

Checks:
    SEMIBR   "\\}" immediately followed by ";" inside math
    SUPINT   a big operator stolen into an exponent ("^{\\int...}")
    LIMIT    a big operator whose subscript is followed by a relation ("\\int_0 < \\varepsilon")
    ROMAND   a roman differential (" dt", " dx", ...) left outside closing $ or \\]

Usage:
    python mathaudit.py [file ...]      (default: chapters/*.tex)
"""
import argparse
import glob
import re
import sys

BS = chr(92)
D = chr(36)

ENVS = (
    "equation",
    "equation*",
    "align",
    "align*",
    "gather",
    "gather*",
    "multline",
    "multline*",
    "eqnarray",
    "eqnarray*",
    "alignat",
    "alignat*",
    "flalign",
    "flalign*",
    "displaymath",
    "math",
    "split",
    "aligned",
    "gathered",
    "cases",
)


def strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines(keepends=True):
        i = 0
        n = len(line)
        cut = n
        while i < n:
            if line[i] == "\\":
                i += 2
                continue
            if line[i] == "%":
                cut = i
                break
            i += 1
        ending = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
        body = line[:cut]
        if cut < n and ending and not body.endswith(ending):
            body += ending
        out.append(body)
    return "".join(out)


def skip_math(body: str):
    if BS + "}" + ";" in body:
        yield ("SEMIBR", body[:100])
    if re.search(r"\^\s*\{?\s*" + BS + BS + r"(int|sum|oint|iint|prod)", body):
        yield ("SUPINT", body[:100])
    if re.search(
        BS + BS + r"(int|sum|oint)[_^]?\s*[0-9]?\s*(<|>|" + BS + BS + r"leq|" + BS + BS + r"geq)",
        body,
    ):
        yield ("LIMIT", body[:100])
    if re.search(re.escape("\\]") + r"\s*d[tsxyzruvwnm]\b", body):
        yield ("ROMAND", body[-90:])


def blocks(text: str):
    line = 1
    cur = []
    inmath = False
    start = 1
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\n":
            line += 1
        if c == BS and i + 1 < len(text):
            if inmath:
                cur.append(text[i : i + 2])
            i += 2
            continue
        if c == D:
            if inmath:
                yield (start, "".join(cur))
                cur = []
            else:
                start = line
            cur = []
            inmath = not inmath
            i += 1
            continue
        if inmath:
            cur.append(c)
        i += 1
    if inmath:
        yield (start, "".join(cur))

    for m in re.finditer(re.escape(BS + "[") + r"(.*?)" + re.escape(BS + "]"), text, re.S):
        yield (text[: m.start()].count("\n") + 1, m.group(1))
    for env in ENVS:
        pat = re.escape(BS + "begin{" + env + "}") + r"(.*?)" + re.escape(BS + "end{" + env + "}")
        for m in re.finditer(pat, text, re.S):
            yield (text[: m.start()].count("\n") + 1, m.group(1))


def scan_text(raw_text: str):
    text = strip_comments(raw_text)
    hits = set()
    for ln, body in blocks(text):
        for tag, snip in skip_math(body):
            hits.add((ln, tag, re.sub(r"\s+", " ", snip)))
    inmath = False
    i = 0
    while i < len(text):
        c = text[i]
        if c == BS and i + 1 < len(text):
            i += 2
            continue
        if c == D:
            if inmath and re.match(r"\s*d[tsxyzruvwnm]\b", text[i + 1 : i + 10]):
                ln = text[:i].count("\n") + 1
                hits.add((ln, "ROMAND", re.sub(r"\s+", " ", text[max(0, i - 60) : i + 9])))
            inmath = not inmath
        i += 1
    return sorted(hits)


def scan(path: str):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return scan_text(fh.read())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "files",
        nargs="*",
        help="TeX files to scan (default: chapters/*.tex)",
    )
    args = parser.parse_args(argv)
    files = args.files or sorted(glob.glob("chapters/*.tex"))
    total = 0
    for f in files:
        hs = scan(f)
        if hs:
            print(f"### {f}  ({len(hs)})")
            for ln, tag, ctx in hs:
                print(f"   L{ln:<5d} {tag:<8s} {ctx}")
            total += len(hs)
    print(f"\n--- {total} findings ---")
    return 0


if __name__ == "__main__":
    sys.exit(main())
