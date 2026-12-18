#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the right-margin equation-number band of original-book pages.

Layout:
  row (default) -- one column per page, side by side (compact, easy to read)
  col           -- one row per page, stacked

Usage:
    python render_orig_strip.py <idx_from> <idx_to> <out.png>
           --pdf <orig.pdf> [--folio-offset 0] [--layout row|col]
           [--scale 3] [--band 335 400]
"""
import argparse
import os
import sys


def load_font():
    from PIL import ImageFont

    fonts = ["DejaVuSans-Bold.ttf", "arialbd.ttf", "arial.ttf"]
    if os.environ.get("WINDIR"):
        fonts.extend(os.path.join(os.environ["WINDIR"], "Fonts", n) for n in fonts[1:])
    for font in fonts:
        try:
            return ImageFont.truetype(font, 22)
        except OSError:
            continue
    return ImageFont.load_default()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("idx_from", type=int, help="0-based start PDF page index")
    parser.add_argument("idx_to", type=int, help="0-based inclusive end PDF page index")
    parser.add_argument("out", help="Output PNG path")
    parser.add_argument(
        "--pdf",
        default=os.environ.get("ORIG_PDF"),
        help="Path to the original book PDF (or set ORIG_PDF env var)",
    )
    parser.add_argument("--folio-offset", type=int, default=0)
    parser.add_argument("--layout", choices=("row", "col"), default="row")
    parser.add_argument("--scale", type=float, default=3.0)
    parser.add_argument(
        "--band",
        nargs=2,
        type=float,
        metavar=("X0", "X1"),
        default=[335.0, 400.0],
        help="Horizontal band x0 x1 in PDF points (default: 335 400)",
    )
    args = parser.parse_args(argv)
    if not args.pdf:
        parser.error("provide --pdf <orig.pdf> or set ORIG_PDF")

    import pymupdf
    from PIL import Image, ImageDraw

    x0, x1 = args.band
    doc = pymupdf.open(args.pdf)
    tiles = []
    for i in range(args.idx_from, min(args.idx_to + 1, doc.page_count)):
        pg = doc[i]
        clip = pymupdf.Rect(x0, 40, x1, pg.rect.height - 40)
        pm = pg.get_pixmap(matrix=pymupdf.Matrix(args.scale, args.scale), clip=clip)
        tiles.append(
            (
                i - args.folio_offset,
                Image.frombytes("RGB", (pm.width, pm.height), pm.samples),
            )
        )
    if not tiles:
        parser.error("no pages in range")

    f = load_font()
    if args.layout == "row":
        w = sum(t[1].width + 14 for t in tiles) + 20
        h = max(t[1].height for t in tiles) + 42
        cv = Image.new("RGB", (w, h), "white")
        dr = ImageDraw.Draw(cv)
        x = 12
        for folio, img in tiles:
            dr.text((x, 8), f"p{folio}", fill=(180, 0, 0), font=f)
            dr.line([(x - 4, 36), (x - 4, h)], fill=(215, 215, 215), width=2)
            cv.paste(img, (x, 40))
            x += img.width + 14
    else:
        w = max(t[1].width for t in tiles) + 80
        h = sum(t[1].height + 20 for t in tiles) + 20
        cv = Image.new("RGB", (w, h), "white")
        dr = ImageDraw.Draw(cv)
        y = 12
        for folio, img in tiles:
            dr.text((8, y + 4), f"p{folio}", fill=(180, 0, 0), font=f)
            cv.paste(img, (78, y))
            y += img.height + 20
    cv.save(args.out)
    print(
        f"saved {args.out}  {cv.width}x{cv.height}  ({len(tiles)} pages, {args.layout} layout)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
