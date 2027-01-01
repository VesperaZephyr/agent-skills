"""Shared PDF primitives for math-pdf-bookmark scripts and audits."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from pathlib import Path

import pymupdf

XYZ_RE = re.compile(r"/XYZ\s+(-?[\d.]+|null)\s+(-?[\d.]+|null)")
NAMED_D_RE = re.compile(r"/D\s*(?:\(([^)]*)\)|/([^\s/<>\[\]()]+))")
JUNK_LABEL_RE = re.compile(
    r"(?:\.(?:jpe?g|png|tiff?|bmp|jp2|webp|pdg)$|"
    r"^(?:bok|cov|leg|fow|att|!)\d+|"
    r"anna(?:'s|\\220s)?\s*archive|"
    r"duxiu|superstar)",
    re.I,
)
CTRL_GARBAGE_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
LATIN1_SUPP_RE = re.compile(r"[\u0080-\u00ff]")
LATIN1_OK_MATH = set("°±·×÷§©®¬µ¶")


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_bytes(path: str | Path, data: bytes, *, exclusive: bool = False) -> None:
    target = Path(path)
    if exclusive:
        with target.open("xb") as fp:
            fp.write(data)
        return
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        tmp.write_bytes(data)
        os.replace(tmp, target)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def atomic_write_text(
    path: str | Path, text: str, *, encoding: str = "utf-8", exclusive: bool = False
) -> None:
    atomic_write_bytes(path, text.encode(encoding), exclusive=exclusive)


def atomic_write_json(path: str | Path, obj, *, exclusive: bool = False, indent: int = 2) -> None:
    text = json.dumps(obj, ensure_ascii=False, indent=indent) + "\n"
    atomic_write_text(path, text, exclusive=exclusive)


def parse_page_spec(spec: str, total_pages: int, *, page_base: int = 1) -> list[int]:
    """Parse '1-5,10,12-14' into sorted unique 0-based page indices."""
    if page_base not in (0, 1):
        raise ValueError(f"page_base must be 0 or 1, got {page_base}")
    if not spec or not spec.strip():
        return list(range(total_pages))
    out: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a_s, b_s = part.split("-", 1)
            a, b = int(a_s.strip()) - page_base, int(b_s.strip()) - page_base
            if a > b:
                raise ValueError(f"Invalid page range: {part!r}")
            for p in range(a, b + 1):
                if not 0 <= p < total_pages:
                    raise ValueError(f"Page out of bounds for {total_pages}-page PDF: {part!r}")
                out.add(p)
        else:
            p = int(part) - page_base
            if not 0 <= p < total_pages:
                raise ValueError(f"Page out of bounds for {total_pages}-page PDF: {part!r}")
            out.add(p)
    return sorted(out)


def pdf_top_to_view_y(page: pymupdf.Page, top_pdf: float) -> float:
    """Convert raw PDF /XYZ top (user space) to visual distance from visible page top (rotation==0).

    Uses page.transformation_matrix rather than page.cropbox.y1 - top_pdf because
    PyMuPDF's page.cropbox is in top-down MediaBox coordinates and disagrees with
    the PDF /CropBox upper-right Y whenever MediaBox.y0 != 0 or cropping is asymmetric.
    """
    return float((pymupdf.Point(0.0, top_pdf) * page.transformation_matrix).y)


def pdf_point_to_view(page: pymupdf.Page, left_pdf: float | None, top_pdf: float | None) -> pymupdf.Point | None:
    """Convert raw PDF /XYZ (left, top) to visual page coordinates (respecting MediaBox/CropBox and rotation)."""
    if top_pdf is None:
        return None
    pt = pymupdf.Point(0.0 if left_pdf is None else float(left_pdf), float(top_pdf))
    pt = pt * page.transformation_matrix
    if page.rotation:
        pt = pt * page.rotation_matrix
    return pt


def _extract_named_dest_key(val: str) -> str | None:
    if not val:
        return None
    m = NAMED_D_RE.search(val)
    if m:
        return m.group(1) if m.group(1) is not None else m.group(2)
    s = val.strip()
    if s.startswith("(") and s.endswith(")"):
        return s[1:-1]
    if s.startswith("/") and " " not in s and "[" not in s:
        return s[1:]
    return None


def resolve_raw_dest(
    doc: pymupdf.Document,
    item_xref: int | None,
    *,
    named_dests: dict | None = None,
    dest_dict: dict | None = None,
) -> dict:
    """Read raw /XYZ or named destination from an outline or link xref without PyMuPDF echo.

    Returns dict with keys: kind, left, top, page0, nameddest, raw, reason.
    """
    if named_dests is None:
        try:
            named_dests = doc.resolve_names() or {}
        except Exception:
            named_dests = {}

    raw = ""
    raw_kind = ""
    if item_xref:
        for key in ("A", "Dest"):
            kind, val = doc.xref_get_key(item_xref, key)
            if kind != "null" and val:
                raw = val
                raw_kind = key
                if "/XYZ" in val:
                    break

    # 1. Direct /XYZ
    if raw and "/XYZ" in raw:
        m = XYZ_RE.search(raw)
        if m:
            left = None if m.group(1) == "null" else float(m.group(1))
            top = None if m.group(2) == "null" else float(m.group(2))
            reason = "/XYZ 未锁定纵坐标(top=null)" if top is None else ""
            return {
                "kind": "xyz",
                "left": left,
                "top": top,
                "page0": None,
                "nameddest": None,
                "raw": raw,
                "reason": reason,
            }

    # 2. Named destination via dest_dict or raw /A /D or /Dest
    nd_name = None
    if isinstance(dest_dict, dict) and dest_dict.get("nameddest"):
        nd_name = str(dest_dict["nameddest"])
    if not nd_name and raw:
        nd_name = _extract_named_dest_key(raw)
    if nd_name:
        entry = named_dests.get(nd_name)
        if entry is None and nd_name.startswith("/"):
            entry = named_dests.get(nd_name[1:])
        if isinstance(entry, dict) and "page" in entry:
            to = entry.get("to")
            left = float(to[0]) if isinstance(to, (tuple, list)) and len(to) >= 2 and to[0] is not None else None
            top = float(to[1]) if isinstance(to, (tuple, list)) and len(to) >= 2 and to[1] is not None else None
            reason = "" if top is not None else f"命名目标 {nd_name!r} 未锁定纵坐标"
            return {
                "kind": "named_xyz" if top is not None else "named_non_xyz",
                "left": left,
                "top": top,
                "page0": int(entry["page"]),
                "nameddest": nd_name,
                "raw": raw or f"nameddest:{nd_name}",
                "reason": reason,
            }
        return {
            "kind": "named_missing",
            "left": None,
            "top": None,
            "page0": None,
            "nameddest": nd_name,
            "raw": raw,
            "reason": f"命名目标未解析: {nd_name!r}",
        }

    # 3. Non-/XYZ or URI or empty
    if raw:
        if "/URI" in raw:
            reason = "外部 URI 动作，无页内坐标"
        else:
            reason = f"目标非 /XYZ ({raw_kind}，如 /Fit)，无纵坐标"
        return {
            "kind": "non_xyz",
            "left": None,
            "top": None,
            "page0": None,
            "nameddest": None,
            "raw": raw,
            "reason": reason,
        }

    return {
        "kind": "none",
        "left": None,
        "top": None,
        "page0": None,
        "nameddest": None,
        "raw": "",
        "reason": "无原始目标(A/Dest 皆空); 书签可能失效或指向 URI",
    }


def native_scan_dpi(
    page: pymupdf.Page,
    *,
    default_dpi: int = 200,
    min_dpi: int = 150,
    max_dpi: int = 300,
    min_width_px: int = 1000,
    max_dim_px: int = 2800,
) -> int:
    """Compute a safe OCR render DPI matched to the page's embedded scan image.

    Also caps pixel dimensions on giant-point-canvas PDFs (e.g. ABBYY 2480x3508 pt
    pages where 1 pt == 1 px at 300 dpi) so renders never explode past WinRT limits.
    """
    imgs = page.get_images(full=True)
    w_in = max(page.rect.width / 72.0, 0.1)
    h_in = max(page.rect.height / 72.0, 0.1)
    max_safe_dpi = max(36.0, min(max_dim_px / w_in, (max_dim_px * 1.45) / h_in))
    if not imgs:
        return int(round(min(float(default_dpi), max_safe_dpi)))
    best_w = max(info[2] for info in imgs if info[2] > 0)
    nat = best_w / w_in
    if nat < min_dpi and w_in * nat >= min_width_px:
        # Giant-pt canvas (e.g. 2480 pt wide with 2480 px image -> nat=72 dpi): keep native!
        dpi = nat
    else:
        dpi = max(float(min_dpi), min(float(max_dpi), nat))
        if w_in * dpi < min_width_px:
            dpi = min(float(max_dpi), max(dpi, float(min_width_px) / w_in, 200.0))
    dpi = min(dpi, max_safe_dpi)
    return max(36, int(round(dpi)))


def document_scan_dpi(
    doc: pymupdf.Document,
    pages0: list[int] | None = None,
    *,
    default_dpi: int = 200,
    min_dpi: int = 150,
    max_dpi: int = 300,
) -> int:
    """Sample representative pages to choose one consistent render DPI for the document."""
    n = len(doc)
    if pages0 is None:
        if n <= 12:
            pages0 = list(range(n))
        else:
            pages0 = sorted({min(n - 3, int(i * (n - 3) / 10)) for i in range(11)})
    dpis = sorted(native_scan_dpi(doc[p], default_dpi=default_dpi, min_dpi=min_dpi, max_dpi=max_dpi) for p in pages0)
    return dpis[len(dpis) // 2] if dpis else default_dpi


def is_junk_page_label(label: str) -> bool:
    """Return True if a page label looks like a scan filename or archive watermark."""
    return bool(JUNK_LABEL_RE.search((label or "").strip()))


def is_corrupt_text_layer(texts: list[str]) -> bool:
    """Detect broken ToUnicode CMap / legacy custom-encoded CJK-LaTeX text layers."""
    joined = "".join(t for t in texts if t)
    non_ws = [c for c in joined if not c.isspace()]
    if len(non_ws) < 200:
        return False
    ctrl = sum(1 for c in non_ws if CTRL_GARBAGE_RE.match(c))
    l1 = sum(1 for c in non_ws if LATIN1_SUPP_RE.match(c) and c not in LATIN1_OK_MATH)
    # High density of control bytes or Latin-1-supplement mojibake (e.g. legacy pdfTeX CJK fonts)
    return (ctrl / len(non_ws) >= 0.02) or ((ctrl + l1) / len(non_ws) >= 0.12)


def classify_pdf_layer(doc: pymupdf.Document) -> dict:
    """Classify a PDF via 11-page spread sampling (excluding last 2 metadata pages)."""
    n = len(doc)
    if n <= 12:
        sample = list(range(n))
    else:
        sample = sorted({min(n - 3, int(i * (n - 3) / 10)) for i in range(11)})
    text_pages = 0
    img_pages = 0
    vis_spans = 0
    invis_spans = 0
    char_counts = []
    page_texts = []
    for i in sample:
        pg = doc[i]
        txt = pg.get_text().strip()
        page_texts.append(txt)
        chars = len(txt)
        char_counts.append(chars)
        if chars >= 100:
            text_pages += 1
        if pg.get_images():
            img_pages += 1
        for sp in pg.get_texttrace():
            if sp.get("type") == 3:
                invis_spans += 1
            else:
                vis_spans += 1

    # Detect pure-scan PDFs whose ONLY text is an identical repeating watermark/banner
    non_empty = [t for t in page_texts if t]
    repeating_watermark = False
    if len(non_empty) >= max(3, len(sample) // 2) and img_pages >= max(1, len(sample) // 2):
        top_txt, top_cnt = max(((t, non_empty.count(t)) for t in set(non_empty)), key=lambda x: x[1])
        if top_cnt >= 0.8 * len(non_empty) and len(top_txt) <= 250:
            repeating_watermark = True

    corrupt_cmap = (not repeating_watermark) and is_corrupt_text_layer(page_texts)

    half = max(1, len(sample) // 2)
    if repeating_watermark:
        mode = "pure-scan-watermarked"
    elif text_pages < half:
        mode = "pure-scan" if img_pages >= half else "sparse-text"
    elif corrupt_cmap:
        mode = "born-digital-corrupt-cmap" if img_pages < half else "scan-corrupt-ocr"
    elif invis_spans > vis_spans and img_pages >= half:
        mode = "scan-with-ocr"
    elif vis_spans > 0 and invis_spans == 0:
        mode = "born-digital"
    else:
        mode = "mixed"
    return {
        "mode": mode,
        "text_layer_corrupt": corrupt_cmap,
        "repeating_watermark": repeating_watermark,
        "sample_pages": [p + 1 for p in sample],
        "text_pages": text_pages,
        "img_pages": img_pages,
        "median_chars": sorted(char_counts)[len(char_counts) // 2] if char_counts else 0,
        "visible_spans": vis_spans,
        "invisible_spans": invis_spans,
        "native_dpi": document_scan_dpi(doc, sample),
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf", nargs="?", help="Optional PDF to classify (layer mode & native scan DPI)")
    args = ap.parse_args()
    if args.pdf:
        with pymupdf.open(args.pdf) as d:
            info = classify_pdf_layer(d)
            info["pages"] = len(d)
            info["toc_count"] = len(d.get_toc(simple=False))
            info["junk_labels"] = sum(1 for pg in d if is_junk_page_label(pg.get_label()))
            print(json.dumps(info, ensure_ascii=False, indent=2))

