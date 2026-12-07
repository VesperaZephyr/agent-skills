#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""List every footnote-looking block of an OCR block dump and flag uncovered markers.

Usage:
    python footnote_survey.py <block-file> [FN_TOP]
"""
import argparse
import os
import re
import sys
from collections import defaultdict

BLOCK = re.compile(
    r"^<<p(\d+)\|([a-z_]+)\|bbox=\[([^\]]*)\]>>(.*?)(?=^<<p|\Z)", re.S | re.M
)
HEAD = re.compile(r"^\s*\$\s*\^\{?(\d+)\}?\s*\$\s*(\S.*)$", re.S)

KNOWN = (
    r"\$\s*\^\{?(\d+)\}?\s*\$",
    r"\{\s*~\s*\}\s*\^\{?(\d+)\}?",
    r"\^\{\s*\\mathrm\{\s*~?\s*(\d+)\s*~?\s*\}\s*\}",
    r"\{\}\^\{?(\d+)\}?",
    r"\\ldots\s*\^\{?(\d+)\}?",
    r"(?<=[.,;:!?])\s*~?\s*\^\{?(\d+)\}?",
)
SUP = {
    "\u00b9": "1",
    "\u00b2": "2",
    "\u00b3": "3",
    "\u2070": "0",
    "\u2074": "4",
    "\u2075": "5",
    "\u2076": "6",
    "\u2077": "7",
    "\u2078": "8",
    "\u2079": "9",
}


def y0_of(bbox: str) -> float:
    try:
        return float(bbox.split(",")[1])
    except (IndexError, ValueError):
        return 0.0


def survey_text(text: str, fn_top: float = 950.0):
    blocks = [
        (m.group(1), m.group(2), m.group(3), m.group(4)) for m in BLOCK.finditer(text)
    ]
    notes = defaultdict(list)
    for pg, lab, bb, c in blocks:
        h = HEAD.match(c)
        if not h:
            continue
        if lab == "footnote" or re.match(r"^\S", h.group(2)):
            notes[int(h.group(1))].append((pg, lab, y0_of(bb)))

    found = {}
    for pg, lab, _, c in blocks:
        if lab not in (
            "text",
            "display_formula",
            "inline_formula",
            "footnote",
            "paragraph_title",
        ):
            continue
        flat = re.sub(r"\s+", " ", c)
        probe = flat
        for pat in KNOWN:
            probe = re.sub(pat, " ", probe)
        probe = re.sub("[%s]+" % "".join(SUP), " ", probe)
        for m in re.finditer(
            r"(?<=[.,;:!?$])\s*~?\s*\^\s*\{?\s*[^}\s]{0,10}\s*\}?", probe
        ):
            found.setdefault(
                (pg, m.group(0).strip()), flat[max(0, m.start() - 45) : m.start() + 25]
            )
    return notes, found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("block_file", help="Path to OCR blocks markdown file")
    parser.add_argument(
        "fn_top",
        nargs="?",
        type=float,
        default=950.0,
        help="y0 threshold below which naive footer collection misses notes (default: 950)",
    )
    args = parser.parse_args(argv)

    with open(args.block_file, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    notes, found = survey_text(text, fn_top=args.fn_top)

    print("== footnote heads (%s) ==" % os.path.basename(args.block_file))
    print("   %-5s %-8s %-6s %-6s %s" % ("note", "page", "label", "y0", "flag"))
    for num in sorted(notes):
        for pg, lab, y0 in notes[num]:
            flags = []
            if y0 <= args.fn_top:
                flags.append("y0<=%g: NOT collected by a naive test" % args.fn_top)
            if len(notes[num]) > 1:
                flags.append("number repeats: dict key collides")
            print("   %-5d %-8s %-6s %-6g %s" % (num, pg, lab, y0, "; ".join(flags)))

    print()
    print("== superscripts in a footnote position that no known pattern covers ==")
    if not found:
        print("   (none -- every reference matches one of the seven forms)")
    for (pg, tok), ctx in sorted(found.items()):
        print("   p%-5s %-14s ...%s" % (pg, tok, ctx))
    print()
    print("== footnote numbers that repeat (a {number: text} dict would collide) ==")
    rep = {n: v for n, v in notes.items() if len(v) > 1}
    if not rep:
        print("   (none)")
    for n in sorted(rep):
        print("   note %-4d on pages %s" % (n, ", ".join(p for p, _, _ in rep[n])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
