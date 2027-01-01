"""Build clickable internal /Link annotations on printed TOC pages from reviewed TOC boxes + destinations.

Input plan JSON (1-based physical pages, top-down PDF points):
{
  "source_sha256": "...",       // optional; if set, verified against source PDF
  "page_base": 1,
  "entries": [
    {
      "toc_page": 5,
      "boxes": [[72, 120, 420, 134], [90, 136, 310, 148]],   // one or more lines (continuation lines supported)
      "target_page": 17,
      "target_y": 84.5,
      "title": "1.1 Introduction"
    }
  ]
}

You can also generate a draft plan automatically from a searchable PDF's TOC pages
and a reviewed bookmark items.json via `match`, review it, and apply via `apply`.
Never modifies the source PDF; writes exclusively to a new file and verifies
content streams, navigation, non-overlap, and raw /XYZ destinations.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import unicodedata
from pathlib import Path

import pymupdf

from _pdf_common import (
    atomic_write_bytes,
    atomic_write_json,
    parse_page_spec,
    pdf_top_to_view_y,
    resolve_raw_dest,
    sha256_file,
)
from ocr_rows import parse_header


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"[.．·•…\-—_]{2,}\s*[0-9ivxlcdm]+\s*$", "", s)
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", s)


def _cluster_spans_into_lines(page: pymupdf.Page, y_tol: float = 3.5) -> list[dict]:
    """Cluster text spans into visual lines (handles split number/title/page spans)."""
    h = page.rect.height
    spans = []
    for blk in page.get_text("dict").get("blocks", []):
        for ln in blk.get("lines", []):
            for sp in ln.get("spans", []):
                t = (sp.get("text") or "").strip()
                if not t:
                    continue
                r = pymupdf.Rect(sp["bbox"])
                if r.y0 < 0.04 * h or r.y1 > 0.96 * h:
                    continue
                spans.append((r, t))
    spans.sort(key=lambda item: (item[0].y0, item[0].x0))
    rows: list[list[tuple[pymupdf.Rect, str]]] = []
    for r, t in spans:
        placed = False
        for row in reversed(rows):
            ry = sum(x[0].y0 for x in row) / len(row)
            if abs(r.y0 - ry) <= y_tol:
                row.append((r, t))
                placed = True
                break
        if not placed:
            rows.append([(r, t)])
    out = []
    for row in rows:
        row.sort(key=lambda x: x[0].x0)
        # Deduplicate double-drawn text layer spans
        dedup = []
        for r, t in row:
            if dedup and dedup[-1][1] == t and abs(dedup[-1][0].x0 - r.x0) < 4.0:
                continue
            dedup.append((r, t))
        box = pymupdf.Rect(dedup[0][0])
        for r, _ in dedup[1:]:
            box |= r
        out.append({"box": [round(box.x0, 2), round(box.y0, 2), round(box.x1, 2), round(box.y1, 2)],
                    "text": " ".join(t for _, t in dedup)})
    return out


def _leading_num(s: str) -> str | None:
    m = re.match(r"^\s*(?:§\s*|Chapter\s+|Section\s+|第\s*)?([0-9]+(?:\.[0-9]+)*)\b", s or "", re.I)
    return m.group(1) if m else None


def _clamp_adjacent_vertical_overlaps(entries: list[dict], max_ratio: float = 0.45) -> None:
    """Trim minor OCR/font line-bbox vertical overlaps (< max_ratio of line height) at midpoint."""
    flat = []
    for ent in entries:
        for bi, box in enumerate(ent["boxes"]):
            flat.append((ent["toc_page"], box, ent, bi))
    by_page: dict[int, list] = {}
    for item in flat:
        by_page.setdefault(item[0], []).append(item)
    for p1, items in by_page.items():
        items.sort(key=lambda x: (x[1][1], x[1][0]))
        for i in range(len(items) - 1):
            a, b = items[i][1], items[i + 1][1]
            # Horizontally overlapping and minor vertical ascender/descender overlap
            if min(a[2], b[2]) > max(a[0], b[0]):
                ov = a[3] - b[1]
                limit = max(3.5, max_ratio * min(a[3] - a[1], b[3] - b[1]))
                if 0.0 <= ov <= limit:
                    mid = (a[3] + b[1]) / 2.0
                    a[3] = round(mid - 0.15, 2)
                    b[1] = round(mid + 0.15, 2)


def _cluster_winocr_words_into_lines(
    words_path: Path,
    p1_set: set[int],
    page_heights: dict[int, float],
    page_base: int = 1,
    y_tol: float = 4.5,
) -> dict[int, list[dict]]:
    """Cluster WinOCR -Words output into visual lines for scanned TOC matching."""
    by_page: dict[int, list[tuple[pymupdf.Rect, str]]] = {p1: [] for p1 in p1_set}
    with words_path.open(encoding="utf-8-sig") as fh:
        header = parse_header(fh.readline().strip())
        if not header or header["dpi"] * header["scale"] <= 0:
            raise ValueError("WinOCR -Words file missing valid #dpi=...;scale=... header")
        px_to_pt = 72.0 / (header["dpi"] * header["scale"])
        cur_p1: int | None = None
        for raw in fh:
            if raw.startswith("#####"):
                m = re.search(r"page_(\d+)\.png", raw)
                if m:
                    num = int(m.group(1))
                    cur_p1 = num if page_base == 1 else num + 1
                else:
                    cur_p1 = None
                continue
            if cur_p1 not in p1_set:
                continue
            parts = raw.rstrip("\r\n").split("\t", 4)
            if len(parts) < 5:
                continue
            y, x0, x1, h_px, text = parts
            text = unicodedata.normalize("NFKC", text).strip()
            if not text:
                continue
            y0_pt = int(y) * px_to_pt
            x0_pt = int(x0) * px_to_pt
            x1_pt = int(x1) * px_to_pt
            y1_pt = (int(y) + int(h_px)) * px_to_pt
            if x1_pt <= x0_pt or y1_pt <= y0_pt:
                continue
            ph = page_heights[cur_p1]
            if y0_pt < 0.04 * ph or y1_pt > 0.96 * ph:
                continue
            by_page[cur_p1].append((pymupdf.Rect(x0_pt, y0_pt, x1_pt, y1_pt), text))

    result: dict[int, list[dict]] = {}
    for p1, spans in by_page.items():
        spans.sort(key=lambda item: ((item[0].y0 + item[0].y1) * 0.5, item[0].x0))
        rows: list[list[tuple[pymupdf.Rect, str]]] = []
        for r, t in spans:
            yc = (r.y0 + r.y1) * 0.5
            placed = False
            for row in reversed(rows):
                ryc = sum((x[0].y0 + x[0].y1) * 0.5 for x in row) / len(row)
                if abs(yc - ryc) <= y_tol:
                    row.append((r, t))
                    placed = True
                    break
            if not placed:
                rows.append([(r, t)])
        out = []
        for row in rows:
            row.sort(key=lambda x: x[0].x0)
            box = pymupdf.Rect(row[0][0])
            for r, _ in row[1:]:
                box |= r
            out.append({
                "box": [round(box.x0, 2), round(box.y0, 2), round(box.x1, 2), round(box.y1, 2)],
                "text": " ".join(t for _, t in row),
            })
        out.sort(key=lambda item: (item["box"][1], item["box"][0]))
        result[p1] = out
    return result


def match_toc_lines(
    source: Path,
    toc_pages_spec: str,
    items_path: Path,
    out_plan: Path,
    min_score: float = 0.62,
    words_path: Path | None = None,
    words_page_base: int = 1,
) -> dict:
    """Draft a clickable-TOC plan by matching reviewed items.json against lines on printed TOC pages."""
    if out_plan.exists():
        raise FileExistsError(f"Plan file already exists: {out_plan}")
    items = json.loads(items_path.read_text(encoding="utf-8-sig"))
    entries = []
    unmatched = []
    with pymupdf.open(source) as doc:
        p0s = parse_page_spec(toc_pages_spec, len(doc), page_base=1)
        all_lines = []
        if words_path is not None:
            p1_set = {p0 + 1 for p0 in p0s}
            heights = {p0 + 1: doc[p0].rect.height for p0 in p0s}
            ocr_lines = _cluster_winocr_words_into_lines(words_path, p1_set, heights, page_base=words_page_base)
            for p0 in p0s:
                for ln in ocr_lines.get(p0 + 1, []):
                    all_lines.append((p0 + 1, ln))
        else:
            for p0 in p0s:
                for ln in _cluster_spans_into_lines(doc[p0]):
                    all_lines.append((p0 + 1, ln))

        cursor = 0
        for idx, it in enumerate(items):
            title = str(it["title"]).strip()
            nt = _norm(title)
            want_num = _leading_num(title)
            if not nt:
                unmatched.append({"index": idx + 1, "title": title, "reason": "empty normalized title"})
                continue
            best_i, best_sc = None, 0.0
            for j in range(cursor, len(all_lines)):
                p1_cand, ln = all_lines[j]
                if int(it["page"]) == p1_cand:
                    continue
                nl = _norm(ln["text"])
                if not nl:
                    continue
                cand_num = _leading_num(ln["text"])
                if want_num and cand_num and want_num != cand_num:
                    continue
                if nt in nl or nl in nt:
                    sc = min(len(nt), len(nl)) / max(len(nt), len(nl))
                    sc = max(sc, 0.85)
                else:
                    sc = difflib.SequenceMatcher(None, nt, nl).ratio()
                if want_num and cand_num == want_num:
                    sc = min(1.0, sc + 0.08)
                if sc > best_sc:
                    best_sc, best_i = sc, j
                    if sc >= 0.99:
                        break
            if best_i is not None and best_sc >= min_score:
                p1, ln = all_lines[best_i]
                boxes = [list(ln["box"])]
                # Check if next line is an obvious continuation (no leading number, close vertical gap, indented, doesn't match next item)
                if best_i + 1 < len(all_lines) and all_lines[best_i + 1][0] == p1:
                    nxt = all_lines[best_i + 1][1]
                    gap = nxt["box"][1] - ln["box"][3]
                    nxt_norm = _norm(nxt["text"])
                    next_item_norm = _norm(items[idx + 1]["title"]) if idx + 1 < len(items) else ""
                    if (
                        0 <= gap <= 8.0
                        and nxt["box"][0] >= ln["box"][0] - 2.0
                        and not re.match(r"^(?:chapter|section|part|appendix|第|\d+(?:\.\d+)*)\b", nxt["text"].strip(), re.I)
                        and (not next_item_norm or difflib.SequenceMatcher(None, next_item_norm, nxt_norm).ratio() < 0.55)
                        and nxt_norm
                        and nxt_norm in nt
                    ):
                        boxes.append(list(nxt["box"]))
                        best_i += 1
                entries.append({
                    "toc_page": p1,
                    "boxes": boxes,
                    "target_page": int(it["page"]),
                    "target_y": float(it["y"]),
                    "title": title,
                    "matched_text": ln["text"],
                    "score": round(best_sc, 3),
                })
                cursor = best_i + 1
            else:
                unmatched.append({"index": idx + 1, "title": title, "best_score": round(best_sc, 3)})

    _clamp_adjacent_vertical_overlaps(entries)
    plan = {
        "source_sha256": sha256_file(source),
        "page_base": 1,
        "matched": len(entries),
        "unmatched_count": len(unmatched),
        "unmatched": unmatched,
        "entries": entries,
    }
    atomic_write_json(out_plan, plan, exclusive=True)
    return plan


def apply_toc_links(source: Path, plan_path: Path, output: Path, *, link_border: str = "hidden") -> dict:
    """Apply reviewed clickable-TOC links onto a new PDF copy and verify raw destinations + content immutability."""
    src_p, out_p = source.resolve(), output.resolve()
    if src_p == out_p:
        raise ValueError("Refusing to overwrite source PDF")
    if out_p.exists():
        raise FileExistsError(f"Output already exists: {out_p}")
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    expected_sha = plan.get("source_sha256")
    if expected_sha and expected_sha != sha256_file(src_p):
        raise ValueError("Source SHA-256 mismatch; plan is stale")
    entries = plan.get("entries") or []
    if not entries:
        raise ValueError("Plan has no entries")

    added_specs = []
    before_counts = {}
    with pymupdf.open(src_p) as doc:
        touched = set()
        for idx, ent in enumerate(entries, 1):
            tp = int(ent["toc_page"])
            dp = int(ent["target_page"])
            ty = float(ent["target_y"])
            if not (1 <= tp <= len(doc) and 1 <= dp <= len(doc)):
                raise ValueError(f"Entry {idx} page out of bounds: {ent!r}")
            src_pg = doc[tp - 1]
            dst_pg = doc[dp - 1]
            if src_pg.rotation or dst_pg.rotation:
                raise ValueError(f"Entry {idx} touches rotated page (tp={tp}, dp={dp})")
            if not (0.0 <= ty <= dst_pg.rect.height):
                raise ValueError(f"Entry {idx} target_y out of range: {ty}")
            if tp - 1 not in before_counts:
                before_counts[tp - 1] = len(src_pg.get_links())
            touched.add(tp - 1)
            existing_rects = [l["from"] for l in src_pg.get_links()]
            existing_rects.extend(pymupdf.Rect(b) for p0, b, _, _ in added_specs if p0 == tp)
            for box in ent["boxes"]:
                rect = pymupdf.Rect(box)
                if rect.is_empty or rect not in src_pg.rect:
                    raise ValueError(f"Entry {idx} invalid box {box} on page {tp}")
                if any(rect.intersects(r) for r in existing_rects):
                    raise ValueError(f"Entry {idx} box overlaps existing link on page {tp}: {box}")
                src_pg.insert_link({
                    "kind": pymupdf.LINK_GOTO,
                    "from": rect,
                    "page": dp - 1,
                    "to": pymupdf.Point(0.0, ty),
                })
                existing_rects.append(rect)
                added_specs.append((tp, list(rect), dp, ty))
        raw_data = doc.tobytes()

    # Apply border styling on cleanly reopened document (avoids PyMuPDF reload_page pointer assert)
    with pymupdf.open(stream=raw_data, filetype="pdf") as styled:
        for p0 in sorted(touched):
            links = styled[p0].get_links()
            for l in links[before_counts[p0]:]:
                lx = l["xref"]
                if link_border == "red":
                    styled.xref_set_key(lx, "Border", "[0 0 0.65]")
                    styled.xref_set_key(lx, "BS", "<< /Type /Border /W 0.65 /S /S >>")
                    styled.xref_set_key(lx, "C", "[1 0 0]")
                else:
                    styled.xref_set_key(lx, "Border", "[0 0 0]")
                    styled.xref_set_key(lx, "BS", "<< /Type /Border /W 0 /S /S >>")
        data = styled.tobytes(deflate=True)

    # Reopen and verify content streams, navigation, and every added raw /XYZ destination
    with pymupdf.open(src_p) as orig, pymupdf.open(stream=data, filetype="pdf") as check:
        if orig.get_toc(False) != check.get_toc(False) or orig.get_page_labels() != check.get_page_labels():
            raise ValueError("Navigation changed unexpectedly")
        for p0 in touched:
            if orig[p0].read_contents() != check[p0].read_contents():
                raise ValueError(f"Content stream changed on TOC page {p0 + 1}")
        by_page = {}
        for p0 in touched:
            before_n = len(orig[p0].get_links())
            links = check[p0].get_links()
            if len(links) <= before_n:
                raise ValueError(f"Expected new links on page {p0 + 1}")
            by_page[p0 + 1] = links[before_n:]
        idx_per_page = {p: 0 for p in by_page}
        max_y_err = 0.0
        for tp, box, dp, ty in added_specs:
            l = by_page[tp][idx_per_page[tp]]
            idx_per_page[tp] += 1
            if l["page"] + 1 != dp:
                raise ValueError(f"Target page mismatch on TOC page {tp}")
            res = resolve_raw_dest(check, l["xref"])
            if res["top"] is None:
                raise ValueError(f"Missing raw /XYZ top on TOC link xref={l['xref']}")
            actual_y = pdf_top_to_view_y(check[dp - 1], res["top"])
            err = abs(actual_y - ty)
            max_y_err = max(max_y_err, err)
            if err > 0.25:
                raise ValueError(f"Raw /XYZ landing mismatch on TOC page {tp}: expected {ty}, got {actual_y}")

    atomic_write_bytes(out_p, data, exclusive=True)
    return {"entries": len(entries), "boxes_written": len(added_specs), "max_y_err_pt": round(max_y_err, 5), "out": str(out_p)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    pm = sub.add_parser("match", help="Draft clickable-TOC plan by matching items.json against TOC pages")
    pm.add_argument("--pdf", type=Path, required=True)
    pm.add_argument("--toc-pages", required=True, help="1-based printed TOC pages, e.g. 5-8")
    pm.add_argument("--items", type=Path, required=True, help="Reviewed bookmark items.json")
    pm.add_argument("--out", type=Path, required=True, help="Output plan JSON path")
    pm.add_argument("--min-score", type=float, default=0.62)
    pm.add_argument("--words", type=Path, help="Optional WinOCR -Words dump for scanned TOCs")
    pm.add_argument("--words-page-base", type=int, choices=(0, 1), default=1,
                    help="Page index base in --words filenames (default 1)")

    pa = sub.add_parser("apply", help="Apply reviewed clickable-TOC plan to a new PDF copy")
    pa.add_argument("--pdf", type=Path, required=True)
    pa.add_argument("--plan", type=Path, required=True)
    pa.add_argument("--out", type=Path, required=True)
    pa.add_argument("--link-border", choices=("hidden", "red"), default="hidden")

    args = ap.parse_args()
    if args.cmd == "match":
        res = match_toc_lines(
            args.pdf,
            args.toc_pages,
            args.items,
            args.out,
            min_score=args.min_score,
            words_path=args.words,
            words_page_base=args.words_page_base,
        )
        print(f"matched {res['matched']} entries, unmatched {res['unmatched_count']} -> {args.out}")
    else:
        res = apply_toc_links(args.pdf, args.plan, args.out, link_border=args.link_border)
        print(f"wrote {res['boxes_written']} TOC link boxes ({res['entries']} entries), max_y_err={res['max_y_err_pt']} pt -> {res['out']}")


if __name__ == "__main__":
    main()
