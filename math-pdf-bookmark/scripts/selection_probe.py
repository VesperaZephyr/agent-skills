"""Render a fresh one-based batch or probe text selection inside OCR word boxes."""
import argparse, hashlib, json
from pathlib import Path
import pymupdf as pdf

from _pdf_common import document_scan_dpi
from word_layer import _is_cjk, read_words


def render(source, folder, numbers, dpi="288"):
    folder.mkdir(exist_ok=False)
    with pdf.open(source) as doc:
        if str(dpi).lower() == "auto":
            use_dpi = document_scan_dpi(doc, [n - 1 for n in numbers if 1 <= n <= len(doc)])
        else:
            use_dpi = int(float(dpi))
        if use_dpi <= 0:
            raise ValueError(f"Invalid DPI: {dpi}")
        for n in numbers:
            if not 1 <= n <= len(doc) or doc[n - 1].rotation:
                raise ValueError(n)
            doc[n - 1].get_pixmap(dpi=use_dpi, colorspace=pdf.csGRAY, annots=False).save(
                folder / f"page_{n:04}.png"
            )
    with open(source, "rb") as fp:
        digest = hashlib.file_digest(fp, "sha256").hexdigest()
    (folder / "source.sha256").write_text(digest, encoding="utf-8")
    (folder / "meta.json").write_text(
        json.dumps({"source_sha256": digest, "dpi": use_dpi, "page_base": 1, "pages": list(numbers)}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"rendered {len(numbers)} pages at {use_dpi} dpi -> {folder}")


def _auditable_token(t, lang="en"):
    if lang == "zh":
        # WinOCR zh-Hans-CN -Words emits individual Han characters as 1-char tokens.
        cjk_n = sum(1 for c in t if 0x4E00 <= ord(c) <= 0x9FFF or 0x3400 <= ord(c) <= 0x4DBF)
        return cjk_n >= 1 or (len(t) >= 5 and t.isascii() and t.isalpha())
    return len(t) >= 5 and t.isascii() and t.isalpha()


def audit(source, dump, out, lang="en"):
    _, pages = read_words(dump)
    with pdf.open(source) as doc, open(out, "x", encoding="utf8") as fp:
        for n, (_, _, words) in pages.items():
            p = doc[n - 1]
            tp = p.get_textpage()
            failures = []
            total = 0
            for box, t in words:
                if not _auditable_token(t, lang=lang):
                    continue
                total += 1
                got = tp.extractTextbox(box + (-0.2, -0.2, 0.2, 0.2)).strip()
                if got != t:
                    failures.append([list(box), t, got])
            print(json.dumps(dict(page=n, n=total, exact=total - len(failures), misses=failures), ensure_ascii=False), file=fp, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source")
    cli.add_argument("out", type=Path)
    cli.add_argument("--dpi", default="288", help="Render DPI integer or 'auto' (match native scan resolution)")
    cli.add_argument("--lang", choices=("en", "zh"), default="en", help="Audit token filter: en (ASCII>=5) or zh (CJK>=2 or ASCII>=5)")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--render", nargs="+", type=int)
    group.add_argument("--audit")
    args = cli.parse_args()
    if args.audit:
        audit(args.source, args.audit, args.out, lang=args.lang)
    else:
        render(args.source, args.out, args.render, dpi=args.dpi)
