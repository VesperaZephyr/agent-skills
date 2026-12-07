#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Best-effort per-source math-cluster comparison for translation fidelity.

Usage:
    python math_cluster_audit.py <orig.md> <trans.tex_or_dir>
"""
import argparse
import glob
import os
import re
import sys

MATH_SIGNALS = set(r"\ _ ^ 0123456789+-*/|<>.~=()[]")
GREEK = set("αβγδεζηθικλμνξοπρστυφχψωΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ")
ENGLISH = re.compile(r"\b[a-zA-Z]{3,}\b")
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


def extract_math(text: str):
    clusters = []
    for p in [r"\$\$(.+?)\$\$", r"\$(.+?)\$", r"\\\[(.+?)\\\]", r"\\\((.+?)\\\)"]:
        for m in re.finditer(p, text, re.S):
            clusters.append(m.group(1))
    return clusters


def is_math(seg: str) -> bool:
    has_signal = any(c in MATH_SIGNALS for c in seg) or any(g in seg for g in GREEK)
    if not has_signal:
        return False
    if len(ENGLISH.findall(seg)) >= 3:
        return False
    return True


def normalize(s: str) -> str:
    s = re.sub(r"\\[,;:!]", "", s)
    s = s.replace("~", " ")
    s = re.sub(
        r"\\(mathbb|mathfrak|mathrm|mathbf|mathcal|operatorname|text|textbf|mathit|mathsf|mathscr)\b",
        "",
        s,
    )
    s = re.sub(r"\\([A-Za-z])", r"\1", s)
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"\s+", "", s)
    return s


def clusters_of(text: str):
    return {normalize(c) for c in extract_math(text) if is_math(c)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("orig", help="Original .md/.tex file or directory")
    parser.add_argument("trans", help="Translation .tex file or directory")
    args = parser.parse_args(argv)

    co = clusters_of(load(args.orig))
    ct = clusters_of(load(args.trans))
    only_o = co - ct
    only_t = ct - co
    print("orig clusters: %d | trans clusters: %d" % (len(co), len(ct)))
    print("\n=== ORIG-only (%d) — mostly OCR noise, verify before flagging ===" % len(only_o))
    for c in sorted(only_o):
        print("  ", c[:90])
    print("\n=== TRANS-only (%d) ===" % len(only_t))
    for c in sorted(only_t):
        print("  ", c[:90])
    return 0


if __name__ == "__main__":
    sys.exit(main())
