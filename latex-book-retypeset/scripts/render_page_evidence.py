from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pymupdf


def parse_box(value: str) -> tuple[float, float, float, float]:
    try:
        x0, y0, x1, y1 = map(float, value.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("expected x0,y0,x1,y1") from None
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise argparse.ArgumentTypeError("box must be nonempty and within [0,1]")
    return x0, y0, x1, y1


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Render PDF pages and record evidence provenance.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--page", type=int, required=True, action="append",
                        help="1-based physical page, repeat for multiple pages")
    parser.add_argument("--dpi", type=int, default=150)
    parser.add_argument("--box", type=parse_box,
                        help="normalized x0,y0,x1,y1 from top left of rendered page")
    parser.add_argument("--out", type=Path, required=True,
                        help="new directory for images and manifest")
    args = parser.parse_args()
    if args.dpi <= 0:
        parser.error("--dpi must be positive")

    pdf = args.pdf.resolve()
    digest = sha256(pdf)
    with pymupdf.open(pdf) as doc:
        if not doc.is_pdf or doc.needs_pass:
            parser.error("expected an accessible PDF")
        numbers = list(dict.fromkeys(args.page))
        if any(not 1 <= number <= len(doc) for number in numbers):
            parser.error(f"physical pages must be within 1..{len(doc)}")

        args.out.mkdir(parents=True, exist_ok=False)
        pages = []
        for number in numbers:
            page = doc[number - 1]
            rect = page.rect
            clip = None
            if args.box:
                x0, y0, x1, y1 = args.box
                clip = pymupdf.Rect(
                    rect.x0 + x0 * rect.width, rect.y0 + y0 * rect.height,
                    rect.x0 + x1 * rect.width, rect.y0 + y1 * rect.height,
                )
            pixels = page.get_pixmap(dpi=args.dpi, clip=clip)
            filename = f"page-{number:04d}.png"
            pixels.save(args.out / filename)
            pages.append({
                "physical_page": number,
                "pdf_page_label": page.get_label() or None,
                "image": filename,
                "image_sha256": sha256(args.out / filename),
            })
        if sha256(pdf) != digest:
            raise SystemExit("PDF changed while rendering. Use a fresh output directory and retry.")
        manifest = {
            "pdf": str(pdf), "pdf_sha256": digest, "pdf_pages": len(doc),
            "dpi": args.dpi, "normalized_box": args.box, "pages": pages,
        }
        (args.out / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
