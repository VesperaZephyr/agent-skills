"""Choose whether internal PDF link annotations display a thin red border."""

import argparse
import shutil
from pathlib import Path

import pymupdf


def set_border(doc, xref, style):
    width = "0.65" if style == "red" else "0"
    doc.xref_set_key(xref, "Border", f"[0 0 {width}]")
    doc.xref_set_key(xref, "BS", f"<< /Type /Border /W {width} /S /S >>")
    if style == "red":
        doc.xref_set_key(xref, "C", "[1 0 0]")


def style_links(doc, style, links=None):
    """Set borders on all local GoTo links, or on the supplied annotation IDs."""
    if links is None:
        links = [
            link["xref"] for page in doc for link in page.get_links()
            if link["kind"] == pymupdf.LINK_GOTO and link["xref"] > 0
        ]
    for xref in links:
        set_border(doc, xref, style)
    return len(links)


def style_copy(source, output, style):
    with output.open("xb") as stream, source.open("rb") as original:
        shutil.copyfileobj(original, stream)
    try:
        with pymupdf.open(output) as changed:
            count = style_links(changed, style)
            changed.saveIncr()
        with pymupdf.open(source) as before, pymupdf.open(output) as after:
            if (
                len(before) != len(after)
                or before.get_toc(False) != after.get_toc(False)
                or before.get_page_labels() != after.get_page_labels()
                or before.metadata != after.metadata
            ):
                raise ValueError("Unexpected document structure change")
            for a, b in zip(before, after):
                if (
                    a.get_links() != b.get_links()
                    or a.get_contents() != b.get_contents()
                    or a.rect != b.rect
                ):
                    raise ValueError(f"Unexpected page or link change on page {a.number + 1}")
                for link in b.get_links():
                    if link["kind"] != pymupdf.LINK_GOTO or link["xref"] < 1:
                        continue
                    xref = link["xref"]
                    expected = 0.65 if style == "red" else 0.0
                    if float(after.xref_get_key(xref, "BS/W")[1]) != expected:
                        raise ValueError(f"Border width could not be verified on page {b.number + 1}")
                    if style == "red" and after.xref_get_key(xref, "C")[1] != "[1 0 0]":
                        raise ValueError(f"Border color could not be verified on page {b.number + 1}")
    except Exception:
        output.unlink(missing_ok=True)
        raise
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--link-border", choices=("hidden", "red"), required=True)
    args = parser.parse_args()
    count = style_copy(args.pdf, args.out, args.link_border)
    print(f"Verified {args.link_border} borders for {count} internal links in {args.out}")


if __name__ == "__main__":
    main()
