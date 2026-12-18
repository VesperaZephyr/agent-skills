"""List extracted right-margin tags on an inclusive 1-based physical page range."""
import argparse
import os
from textlayer_eqseq import page_tags

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("which", choices=["orig", "ours"])
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("--pdf")
    parser.add_argument("--xmin", type=float, required=True, help="calibrated band start in points")
    parser.add_argument("--gap-min", type=float, default=8)
    a = parser.parse_args()
    path = a.pdf or (os.getenv("ORIG_PDF") if a.which == "orig" else "main.pdf")
    if not path:
        parser.error("set ORIG_PDF or supply --pdf")
    import pymupdf
    with pymupdf.open(path) as doc:
        if not 1 <= a.first <= a.last <= len(doc):
            parser.error("invalid physical page range")
        count = 0
        for n in range(a.first, a.last + 1):
            tags = page_tags(doc[n-1], a.xmin, a.gap_min)
            print(f"p{n}", *(row["raw"] for row in tags))
            count += len(tags)
        print(f"total {count} tags")
