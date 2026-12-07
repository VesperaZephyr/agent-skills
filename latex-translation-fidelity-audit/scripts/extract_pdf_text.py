#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract clean text from PDF pages for translation-fidelity spot checks.

Usage:
    python extract_pdf_text.py <pdf> <start_page_1based> <end_page_1based> [out.txt]
"""
import argparse
import sys


def clean(s: str) -> str:
    out = []
    for ch in s:
        if ch.isprintable() or ch.isspace() or "\u4e00" <= ch <= "\u9fff":
            out.append(ch)
        else:
            out.append(" ")
    return "".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", help="Path to PDF file")
    parser.add_argument("start", type=int, help="1-based start page")
    parser.add_argument("end", type=int, help="1-based inclusive end page")
    parser.add_argument("out", nargs="?", default=None, help="Optional output .txt file")
    args = parser.parse_args(argv)

    import pymupdf

    doc = pymupdf.open(args.pdf)
    chunks = []
    for i in range(max(0, args.start - 1), min(args.end, doc.page_count)):
        t = clean(doc[i].get_text())
        chunks.append(f"=== page {i + 1} ===\n{t}")
    s = "\n".join(chunks)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(s)
        print("wrote", args.out, "(", len(chunks), "pages )")
    else:
        sys.stdout.write(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
