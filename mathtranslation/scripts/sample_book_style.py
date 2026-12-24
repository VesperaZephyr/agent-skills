"""Sample physical pages for a Chinese edition. Requires PyMuPDF."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
from statistics import median

import pymupdf as fitz


def measure(page):
    box = page.rect
    result = dict(mm=[round(v * 25.4 / 72, 2) for v in (box.width, box.height)],
                  rotation=page.rotation, label=page.get_label(), fonts=[], leading_bp=None)
    if page.rotation:
        result["status"] = "rotated: inspect preview manually"
        return result
    fonts, gaps, lines = Counter(), [], []
    for block in page.get_text("dict", flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)["blocks"]:
        rows = []
        for line in block.get("lines", []):
            if line["dir"][0] < .99:
                continue
            spans = [s for s in line["spans"] if s["text"].strip()]
            if not spans:
                continue
            for span in spans:
                fonts[span["font"], round(span["size"], 1)] += len(span["text"].strip())
            main = max(spans, key=lambda s: len(s["text"].strip()))
            size = round(main["size"], 1)
            rows.append((main["origin"][1], size))
            text = " ".join(s["text"].strip() for s in spans).strip()
            bbox = line.get("bbox") or main.get("bbox")
            bbox_h = round(bbox[3] - bbox[1], 2) if bbox else None
            lines.append(dict(
                text=text[:80],
                font=main["font"],
                size_bp=size,
                size_pt=round(size * 72.27 / 72, 2),
                bbox_height_bp=bbox_h,
                y_bp=round(main["origin"][1], 2),
            ))
        for (a, size), (b, other) in pairwise(rows):
            if size == other and .9 * size <= b - a <= 2 * size:
                gaps.append(b - a)
    body_bp = fonts.most_common(1)[0][0][1] if fonts else None
    body_pt = round(body_bp * 72.27 / 72, 2) if body_bp else None
    heading_candidates = []
    if body_bp:
        larger = [ln for ln in lines if ln["size_bp"] > body_bp * 1.08]
        larger.sort(key=lambda ln: (-ln["size_bp"], ln["y_bp"]))
        for ln in larger[:12]:
            entry = dict(ln)
            entry["ratio_to_body"] = round(ln["size_bp"] / body_bp, 2)
            heading_candidates.append(entry)
    result.update(fonts=[dict(name=f, size_bp=s, chars=n) for (f, s), n in fonts.most_common(10)],
                  body_size_bp=body_bp,
                  body_size_pt=body_pt,
                  heading_candidates=heading_candidates,
                  leading_bp=round(median(gaps), 2) if gaps else None, gap_count=len(gaps),
                  status="unverified text layer" if fonts else "manual measurement required")
    return result


def sample(pdf, pages, out):
    with fitz.open(pdf) as doc:
        if not pages or any(n < 1 or n > len(doc) for n in pages):
            raise ValueError("Use physical page numbers from 1 to %d" % len(doc))
        out.mkdir(parents=True, exist_ok=False)
        digest = sha256()
        with pdf.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1048576), b""):
                digest.update(chunk)
        report = dict(source=str(pdf.resolve()), sha256=digest.hexdigest(), pages=[])
        for n in dict.fromkeys(pages):
            page = doc[n - 1]
            filename = "p%04d.png" % n
            page.get_pixmap(dpi=120, alpha=False).save(str(out / filename))
            report["pages"].append(dict(physical=n, preview=filename, **measure(page)))
        (out / "style.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf8")
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("out", type=Path, help="New evidence directory")
    parser.add_argument("pages", nargs="+", type=int)
    args = parser.parse_args()
    try:
        sample(args.pdf, args.pages, args.out)
    except (OSError, ValueError) as e:
        parser.error(str(e))
