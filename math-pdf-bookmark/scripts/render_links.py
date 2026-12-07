#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render cropped contact sheets with red /Link boxes from report.json for visual review.

Usage:
    python render_links.py <pdf> [report.json] [prefix] [zoom]
"""
import argparse
import json
import sys

import pymupdf as fitz
from PIL import Image, ImageDraw

K2A = {
    "定理": "Thm",
    "命题": "Prop",
    "例": "Ex",
    "引理": "Lem",
    "推论": "Cor",
    "定义": "Def",
    "Equation": "Eq",
    "Section": "Sec",
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", help="Path to PDF containing links")
    parser.add_argument("report", nargs="?", default="report.json", help="Path to report.json")
    parser.add_argument("prefix", nargs="?", default="lsheet", help="Output PNG prefix")
    parser.add_argument("zoom", nargs="?", type=float, default=2.2, help="Render zoom factor")
    args = parser.parse_args(argv)

    with open(args.report, encoding="utf-8") as fh:
        links = json.load(fh)
    doc = fitz.open(args.pdf)

    CW, CH = 620, 210
    COLS, ROWS = 3, 4
    per = COLS * ROWS
    for si in range(0, len(links), per):
        batch = links[si : si + per]
        sheet = Image.new("RGB", (CW * COLS, CH * ROWS), "white")
        dr = ImageDraw.Draw(sheet)
        for k, L in enumerate(batch):
            cx, cy = (k % COLS) * CW, (k // COLS) * CH
            r = fitz.Rect(*L["rect"])
            pg = doc[L["page0"]]
            PW = pg.rect.width
            clip = fitz.Rect(
                max(r.x0 - 55, 0),
                max(r.y0 - 26, 0),
                min(r.x1 + 55, PW),
                r.y1 + 22,
            )
            pix = pg.get_pixmap(matrix=fitz.Matrix(args.zoom, args.zoom), clip=clip, alpha=False)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            mx, my = CW - 20, CH - 40
            sc = min(mx / im.width, my / im.height, 1.0)
            if sc < 1.0:
                im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
            ox, oy = cx + 10, cy + 32
            sheet.paste(im, (ox, oy))
            bx0 = ox + (r.x0 - clip.x0) * args.zoom * sc
            by0 = oy + (r.y0 - clip.y0) * args.zoom * sc
            bx1 = ox + (r.x1 - clip.x0) * args.zoom * sc
            by1 = oy + (r.y1 - clip.y0) * args.zoom * sc
            dr.rectangle([bx0, by0, bx1, by1], outline="red", width=2)
            dr.text(
                (cx + 10, cy + 6),
                "#%d p%d %s %s -> p%d"
                % (
                    si + k + 1,
                    L["page"],
                    K2A.get(L["kind"], L["kind"]),
                    L["num"],
                    L["target_page"],
                ),
                fill="darkred",
            )
        out = "%s_%d.png" % (args.prefix, si // per + 1)
        sheet.save(out)
        print(out, len(batch))
    return 0


if __name__ == "__main__":
    sys.exit(main())
