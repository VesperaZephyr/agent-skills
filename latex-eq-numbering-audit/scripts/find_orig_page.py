#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Locate text in an original scanned/digital PDF by fuzzy phrase search.

Usage:
    python find_orig_page.py --pdf <orig.pdf> [--folio-offset 0] "phrase 1" ["phrase 2" ...]
Or set the ORIG_PDF environment variable instead of passing --pdf.
"""
import argparse
import os
import re
import sys


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdf",
        default=os.environ.get("ORIG_PDF"),
        help="Path to the original book PDF (or set ORIG_PDF env var)",
    )
    parser.add_argument(
        "--folio-offset",
        type=int,
        default=0,
        help="Offset such that printed_folio = pdf_index_0based - folio_offset (default: 0)",
    )
    parser.add_argument("phrases", nargs="+", help="One or more phrases to locate")
    args = parser.parse_args(argv)
    if not args.pdf:
        parser.error("provide --pdf <orig.pdf> or set ORIG_PDF")

    import pymupdf

    doc = pymupdf.open(args.pdf)
    pages = [norm(doc[i].get_text()) for i in range(doc.page_count)]
    for phrase in args.phrases:
        n = norm(phrase)
        print("=" * 70)
        print(f"PHRASE: {phrase!r}   (normalised len={len(n)})")
        hits = []
        first_word = (phrase.split()[0] if phrase.split() else phrase).lower()
        for i, t in enumerate(pages):
            if n and n in t:
                raw = doc[i].get_text()
                pos = max(0, raw.lower().find(first_word))
                snip = re.sub(r"\s+", " ", raw[pos : pos + 110])
                hits.append((i, snip))
        if not hits:
            print("  no match")
        for i, snip in hits[:8]:
            print(f"  idx={i:<4d} folio={i - args.folio_offset:<4d}  {snip}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
