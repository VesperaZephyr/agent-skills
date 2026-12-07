#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probe equation-tag geometry and the horizontal "gap before tag" signature.

A genuine display-equation tag is flush right while the equation itself is
centered, leaving a large horizontal gap before the tag. An in-text reference
such as "... by (2)." has only an interword space (~3 pt) in front of "(2)".

Usage:
    python probe_eq_tags.py --orig <orig.pdf> [--ours main.pdf]
                            [--orig-xmin 365] [--ours-xmin 505]
                            [--orig-pages 20:120] [--ours-pages 15:115]
"""
import argparse
import collections
import os
import re
import sys

TAG = re.compile(r"^\(\s*\d+\s*(?:[\u2032\u2019']*)\s*\)$")


def spans_of_line(line):
    return [s for s in line["spans"] if s["text"].strip()]


def parse_range(spec: str, limit: int):
    a, b = spec.split(":", 1)
    start = max(0, int(a))
    end = min(limit, int(b))
    return list(range(start, end))


def analyse(path: str, label: str, xmin: float, page_spec: str):
    import pymupdf

    doc = pymupdf.open(path)
    pages = parse_range(page_spec, doc.page_count)
    print("#" * 72)
    print(label, "| page0 =", doc[0].rect)
    gaps = []
    samples = []
    for i in pages:
        pg = doc[i]
        for b in pg.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                ss = spans_of_line(ln)
                for k, s in enumerate(ss):
                    t = s["text"].strip()
                    if s["bbox"][2] >= xmin and TAG.match(t):
                        if k > 0:
                            gap = s["bbox"][0] - ss[k - 1]["bbox"][2]
                            prev = ss[k - 1]["text"].strip()[-24:]
                        else:
                            gap = -1.0
                            prev = "(line start)"
                        gaps.append(gap)
                        samples.append((i + 1, round(gap, 1), t, prev))
    hist = collections.Counter()
    for g in gaps:
        if g < 0:
            hist["<0 (line start)"] += 1
        elif g < 4:
            hist["0-4"] += 1
        elif g < 8:
            hist["4-8"] += 1
        elif g < 15:
            hist["8-15"] += 1
        elif g < 30:
            hist["15-30"] += 1
        elif g < 60:
            hist["30-60"] += 1
        else:
            hist[">=60"] += 1
    print("candidates:", len(gaps))
    for k in ["<0 (line start)", "0-4", "4-8", "8-15", "15-30", "30-60", ">=60"]:
        if hist[k]:
            print(f"   gap {k:<16s} {hist[k]}")
    print("   -- smallest-gap samples (likely in-text refs):")
    for s in sorted([x for x in samples if x[1] >= 0])[:12]:
        print("      p%-4d gap=%-6s %-6s after %r" % s)
    print()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--orig",
        default=os.environ.get("ORIG_PDF"),
        help="Path to the original book PDF (or set ORIG_PDF env var)",
    )
    parser.add_argument(
        "--ours",
        default=None,
        help="Optional path to the re-typeset PDF (e.g., main.pdf)",
    )
    parser.add_argument("--orig-xmin", type=float, default=365.0)
    parser.add_argument("--ours-xmin", type=float, default=505.0)
    parser.add_argument("--orig-pages", default="20:120", help="0-based slice a:b")
    parser.add_argument("--ours-pages", default="15:115", help="0-based slice a:b")
    args = parser.parse_args(argv)
    if not args.orig and not args.ours:
        parser.error("provide at least --orig <orig.pdf> or --ours <main.pdf>")

    if args.orig:
        analyse(args.orig, "ORIGINAL", args.orig_xmin, args.orig_pages)
    if args.ours:
        analyse(args.ours, "OURS", args.ours_xmin, args.ours_pages)
    return 0


if __name__ == "__main__":
    sys.exit(main())
