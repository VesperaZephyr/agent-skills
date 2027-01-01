"""Rebuild isolated synthetic OCR streams from full-page WinOCR -Words or JSON word dumps."""
import argparse, json, math, re
from pathlib import Path
import pymupdf as pdf


def _is_cjk(ch):
    o = ord(ch)
    return 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF or 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF


def read_words(path):
    p = Path(path)
    raw_text = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() in (".json", ".jsonl"):
        return _read_words_json(raw_text)
    rows = raw_text.splitlines()
    if not rows:
        raise ValueError("Empty OCR")
    header = re.fullmatch(r"#dpi=([\d.]+);scale=([\d.]+);lang=(.+)", rows.pop(0))
    if not header or float(header[1]) <= 0 or float(header[2]) <= 0:
        raise ValueError("Require positive DPI and positive scale")
    scale = float(header[1]) * float(header[2]) / 72.0
    pages = {}
    for row in rows:
        m = re.fullmatch(r"##### page_(\d+)\.png size=(\d+)x(\d+)", row)
        if m:
            n, w, h = map(int, m.groups())
            if n in pages or n < 1:
                raise ValueError(row)
            words = []
            pages[n] = (w, h, words)
        else:
            y, x, r, h, t = row.split("\t", 4)
            y, x, r, h = map(int, (y, x, r, h))
            if not t.strip() or h <= 0 or r <= x or min(x, y) < 0:
                raise ValueError(row)
            words.append((pdf.Rect(x, y, r, y + h) / scale, t))
    if not pages:
        raise ValueError("Empty OCR")
    return scale, pages


def _read_words_json(raw_text):
    """Read structured JSON/JSONL word dump: {dpi, scale, pages: {1: {size:[w,h], words:[[x0,y0,x1,y1,t],...]}}}."""
    obj = json.loads(raw_text)
    dpi = float(obj.get("dpi", 0))
    img_scale = float(obj.get("scale", 1.0))
    if dpi <= 0 or img_scale <= 0:
        raise ValueError("Require positive dpi and scale in JSON dump")
    scale = dpi * img_scale / 72.0
    unit = obj.get("unit", "pt")
    pages = {}
    for k, entry in (obj.get("pages") or {}).items():
        n = int(k)
        if n in pages or n < 1:
            raise ValueError(f"Invalid or duplicate page key {k!r}")
        w, h = map(int, entry["size"])
        words = []
        for item in entry.get("words", []):
            x0, y0, x1, y1, t = float(item[0]), float(item[1]), float(item[2]), float(item[3]), str(item[4])
            if not t.strip() or y1 <= y0 or x1 <= x0 or min(x0, y0) < 0:
                raise ValueError(item)
            rect = pdf.Rect(x0, y0, x1, y1) if unit == "pt" else (pdf.Rect(x0, y0, x1, y1) / scale)
            words.append((rect, t))
        pages[n] = (w, h, words)
    if not pages:
        raise ValueError("Empty OCR")
    return scale, pages


def image_only(doc, page):
    ids = page.get_contents()
    if page.rotation or not ids or not re.fullmatch(
        rb"\s*(?:/\w+\s*(?:<<[^>]*>>\s*)?BDC\s*)?q\s+(?:[-.0-9]+\s+){6}cm\s+/\w+\s+Do\s+Q(?:\s*EMC)?\s*",
        doc.xref_stream(ids[0]),
    ):
        raise ValueError("Expected unrotated isolated image")
    if len(page.get_images()) != 1 or page.get_xobjects():
        raise ValueError("Unsupported image layout")
    for key in ids[1:]:
        if not re.fullmatch(
            rb"\s*q\s+BT\s+[-.0-9 ]+Tm\s+/\w+\s+[.0-9]+ Tf 3 Tr [0-9. ]+w [0-9. ]+M\s+\[<[a-fA-F0-9]+>\]TJ\s+ET\s+Q\s*",
            doc.xref_stream(key),
        ):
            raise ValueError(f"Unknown content stream {key}")
    return ids[0]


def spaced(words):
    """Place a selectable space between close Latin/ASCII neighbours on one line (never between adjacent CJK)."""
    prev = None
    prev_tok = ""
    for box, token in words:
        if prev is not None:
            gap = box.x0 - prev.x1
            overlap = min(prev.y1, box.y1) - max(prev.y0, box.y0)
            both_cjk = bool(prev_tok) and bool(token) and _is_cjk(prev_tok[-1]) and _is_cjk(token[0])
            if (
                not both_cjk
                and 0.12 < gap < min(13, 1.5 * min(prev.height, box.height))
                and overlap > 0.5 * min(prev.height, box.height)
            ):
                yield pdf.Rect(prev.x1, min(prev.y0, box.y0), box.x0, max(prev.y1, box.y1)), " "
        yield box, token
        prev = box
        prev_tok = token


CID_CJK_FONTS = {"china-s", "china-t", "japan", "korea"}


def _can_helv(token, helv):
    try:
        token.encode("cp1252")
    except UnicodeEncodeError:
        return False
    return all(helv.has_glyph(ord(c)) for c in token)


def _rendered_width(fontname, font_obj, token, size):
    """Exact horizontal span from first glyph origin to last glyph x1."""
    if fontname in CID_CJK_FONTS:
        # Built-in PDF CID CJK fonts advance 1.0*size per glyph in content streams,
        # while the final glyph's bbox extends by its own Font.text_length.
        return (len(token) - 1) * size + font_obj.text_length(token[-1], fontsize=size)
    return font_obj.text_length(token, fontsize=size)


def rebuild(source, dump, out, blank=(), spaces=False, font="auto", fontfile=None):
    scale, pages = read_words(dump)
    blank = set(blank)
    if blank != {n for n, (_, _, words) in pages.items() if not words}:
        raise ValueError("Empty OCR or invalid blank list. Inspect each scan before --blank.")
    helv = pdf.Font("helv")
    if fontfile:
        fixed_name, fixed_obj, font_path = "usr", pdf.Font(fontfile=fontfile), fontfile
    elif font == "auto":
        fixed_name, fixed_obj, font_path = None, pdf.Font("china-s"), None
    else:
        fixed_name, fixed_obj, font_path = font, pdf.Font(font), None
    with pdf.open(source) as src, pdf.open(source) as doc:
        for n, (w, h, words) in pages.items():
            p = doc[n - 1]
            if p.rotation or (w, h) != (
                math.ceil(p.rect.width * scale - 0.001),
                math.ceil(p.rect.height * scale - 0.001),
            ):
                raise ValueError(f"Check full page, DPI and page numbering at {n}")
            if n in blank:
                continue  # Explicitly reviewed empty rows retain all original content.
            if spaces:
                words = list(spaced(words))
                pages[n] = (w, h, words)
            p.set_contents(image_only(doc, p))
            if font_path:
                p.insert_font(fontname=fixed_name, fontfile=font_path)
            shape = p.new_shape()
            for box, t in words:
                if font == "auto" and not font_path:
                    if _can_helv(t, helv):
                        fname, fobj, use_cp1252 = "helv", helv, True
                    else:
                        fname, fobj, use_cp1252 = "china-s", fixed_obj, False
                else:
                    fname, fobj, use_cp1252 = fixed_name, fixed_obj, (fixed_name == "helv")
                if box not in p.rect or any(not fobj.has_glyph(ord(c)) for c in t):
                    raise ValueError((n, box, t))
                size = box.height / (fobj.ascender - fobj.descender)
                base = pdf.Point(box.x0, box.y0 + size * fobj.ascender)
                tw = _rendered_width(fname, fobj, t, size)
                if tw <= 0:
                    raise ValueError((n, box, t))
                stretch = box.width / tw
                rendered = t.encode("cp1252").decode("latin1") if use_cp1252 else t
                if (
                    shape.insert_text(
                        base,
                        rendered,
                        fontname=fname,
                        fontsize=size,
                        render_mode=3,
                        morph=(base, pdf.Matrix(stretch, 1)),
                    )
                    != 1
                ):
                    raise ValueError((n, t))
            shape.commit()
        if font_path:
            doc.subset_fonts()
        data = doc.tobytes(deflate=True)
        with pdf.open(stream=data, filetype="pdf") as check:
            if src.get_toc(False) != check.get_toc(False) or src.get_page_labels() != check.get_page_labels():
                raise ValueError("Navigation changed")
            for n, (_, _, words) in pages.items():
                a, b = src[n - 1], check[n - 1]
                if (
                    a.get_links() != b.get_links()
                    or a.get_pixmap(matrix=pdf.Matrix(2, 2)).digest != b.get_pixmap(matrix=pdf.Matrix(2, 2)).digest
                ):
                    raise ValueError(f"Link or render change at {n}")
                if n in blank:
                    if a.read_contents() != b.read_contents():
                        raise ValueError(f"Blank leaf changed at {n}")
                    continue
                spans = b.get_texttrace()
                if any(s["type"] != 3 for s in spans):
                    raise ValueError("Visible text")
                chars = [c for s in spans for c in s["chars"]]
                pos = 0
                for box, t in words:
                    part = chars[pos : pos + len(t)]
                    if (
                        "".join(chr(c[0]) for c in part).replace(chr(173), "-") != t
                        or abs(part[0][2][0] - box.x0) > 0.25
                        or abs(part[-1][3][2] - box.x1) > 0.35
                    ):
                        raise ValueError((n, t, box, part))
                    pos += len(t)
                if pos != len(chars):
                    raise ValueError("Extra text")
        with open(out, "xb") as stream:
            stream.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "dump", "out"):
        parser.add_argument(name)
    parser.add_argument("--blank", nargs="+", type=int, default=[], help="Reviewed physical pages with empty OCR. Preserve unchanged.")
    parser.add_argument("--spaces", action="store_true", help="Insert spaces between nearby Latin words in reading order.")
    parser.add_argument("--font", default="auto", help="Font name: auto (helv for Latin, china-s for CJK/Unicode), helv, china-s, china-t, japan, korea.")
    parser.add_argument("--fontfile", default=None, help="Optional TTF/OTF/TTC font file path (auto-subsetted).")
    rebuild(**vars(parser.parse_args()))
