#!/usr/bin/env python3
"""Render inline/display math samples from a final PDF for visual font review.

The input TSV must contain the columns `article`, `type`, `pdf_physical_page`
and optionally `rect`, `note`. `type` is `inline` or `display`. `rect` is a
comma-separated PyMuPDF clip rectangle in points (x0,y0,x1,y1); without it the
full page is rendered. The tool produces one PNG per sample, a two-column
contact sheet per article, and a ledger binding every sample to the proof PDF
hash and physical page. It does not judge whether a glyph is correct.
"""

import argparse
import csv
import hashlib
import math
import pathlib
import sys

import pymupdf

FIELDS = ("article", "type", "pdf_physical_page", "rect", "note")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_samples(path):
    samples = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        missing = set(FIELDS[:3]) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        for number, row in enumerate(reader, 2):
            kind = (row.get("type") or "").strip()
            if kind not in {"inline", "display"}:
                raise ValueError(f"{path}:{number}: type must be inline or display")
            page = int((row.get("pdf_physical_page") or "").strip())
            raw_rect = (row.get("rect") or "").strip()
            rect = None
            if raw_rect:
                values = [float(value) for value in raw_rect.split(",")]
                if len(values) != 4:
                    raise ValueError(f"{path}:{number}: rect needs four numbers")
                rect = pymupdf.Rect(*values)
                if rect.is_empty:
                    raise ValueError(f"{path}:{number}: empty rect")
            samples.append({
                "article": (row.get("article") or "").strip() or "all",
                "type": kind,
                "page": page,
                "rect": rect,
                "note": (row.get("note") or "").strip(),
            })
    return samples


def contact_sheet(doc, rows, target, width=400, height=260):
    if not rows:
        return
    margin = 14
    columns = 2
    lines = math.ceil(len(rows) / columns)
    page_width = columns * (width + margin) + margin
    page_height = lines * (height + margin + 14) + margin
    sheet = doc.new_page(width=page_width, height=page_height)
    for index, (sample, evidence) in enumerate(rows):
        column, line = index % columns, index // columns
        x = margin + column * (width + margin)
        y = margin + line * (height + margin + 14)
        sheet.insert_text((x, y + 9), f"{sample['article']} {sample['type']} p.{sample['page']}", fontsize=9)
        sheet.insert_image(
            pymupdf.Rect(x, y + 14, x + width, y + 14 + height),
            filename=str(evidence), keep_proportion=True,
        )
    sheet.get_pixmap(matrix=pymupdf.Matrix(1.4, 1.4)).save(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", help="final LaTeX proof PDF")
    parser.add_argument("samples", help="tab-separated sample TSV")
    parser.add_argument("--out", required=True, help="output directory")
    parser.add_argument("--dpi", type=int, default=200, help="crop resolution (default 200)")
    args = parser.parse_args()

    proof = pathlib.Path(args.proof)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    samples_dir = out / "samples"
    samples_dir.mkdir(exist_ok=True)
    samples = load_samples(pathlib.Path(args.samples))
    doc = pymupdf.open(proof)
    proof_hash = digest(proof)
    matrix = pymupdf.Matrix(args.dpi / 72, args.dpi / 72)
    groups = {}
    ledger = []

    for index, sample in enumerate(samples, 1):
        page_number = sample["page"]
        if not 1 <= page_number <= doc.page_count:
            raise ValueError(f"sample {index}: page {page_number} outside 1..{doc.page_count}")
        page = doc[page_number - 1]
        pixmap = page.get_pixmap(matrix=matrix, clip=sample["rect"], alpha=False)
        evidence = samples_dir / f"{sample['article']}-{sample['type']}-{page_number:03d}-{index:02d}.png"
        pixmap.save(evidence)
        rect = sample["rect"]
        groups.setdefault(sample["article"], []).append((sample, evidence))
        ledger.append({
            "article": sample["article"],
            "type": sample["type"],
            "pdf_physical_page": page_number,
            "rect": "" if rect is None else ",".join(f"{value:g}" for value in rect),
            "evidence": evidence.as_posix(),
            "proof_sha256": proof_hash,
            "note": sample["note"],
        })

    sheets = pymupdf.open()
    for article, rows in groups.items():
        contact_sheet(sheets, rows, out / f"typography-{article}.png")

    ledger_path = out / "typography-samples.tsv"
    with ledger_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("article",) + FIELDS[1:3] + ("rect", "evidence", "proof_sha256", "note"), delimiter="\t")
        writer.writeheader()
        writer.writerows(ledger)

    print(f"{len(samples)} sample(s), {len(groups)} contact sheet(s); ledger: {ledger_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
