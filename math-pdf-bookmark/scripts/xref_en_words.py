"""English scanned-book cross-references from WinOCR -Words dumps (1-based physical pages).

Subcommands:
  scan  : Index theorem-like headings, sections, and bibliography targets from a WinOCR -Words dump
          and emit a reviewable cross-reference plan (index.json, plan.json, skipped.json).
  build : Verify source SHA-256, insert non-overlapping internal /Link annotations onto a new PDF copy
          with optional thin red borders, and verify content immutability + raw /XYZ destinations.
  audit : Verify written /Link annotations in an output PDF against the reviewed plan and WinOCR words.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import json
import re
import unicodedata
from pathlib import Path

import pymupdf

from _pdf_common import (
    atomic_write_bytes,
    atomic_write_json,
    pdf_top_to_view_y,
    resolve_raw_dest,
    sha256_file,
)
from ocr_rows import parse_header

SINGULAR_KINDS = (
    "Theorem",
    "Proposition",
    "Lemma",
    "Corollary",
    "Definition",
    "Remark",
    "Example",
    "Notation",
    "Claim",
    "Fact",
)
PLURAL_TO_SINGULAR = {
    "theorems": "Theorem",
    "propositions": "Proposition",
    "lemmas": "Lemma",
    "corollaries": "Corollary",
    "definitions": "Definition",
    "remarks": "Remark",
    "examples": "Example",
    "notations": "Notation",
    "claims": "Claim",
    "facts": "Fact",
}
ALL_KIND_MAP = {k.lower(): k for k in SINGULAR_KINDS}
ALL_KIND_MAP.update(PLURAL_TO_SINGULAR)

KIND_PAT = "|".join(sorted(ALL_KIND_MAP.keys(), key=len, reverse=True))
STRICT_HEAD_RE = re.compile(
    rf"^({'|'.join(SINGULAR_KINDS)})\s+(\d+(?:\s*[.,\-·∙]\s*[0-9lIO]+){{1,2}})\b",
    re.I,
)
# Case-sensitive prose guard: lowercase continuation words indicate a body mention,
# while capitalized words like "Let ...", "For any ...", "If ..." start a statement.
PROSE_AFTER_RE = re.compile(
    r"^\s*(?:and\b|or\b|is\b|are\b|was\b|were\b|gives?\b|implies?\b|says?\b|shows?\b|"
    r"states?\b|tells?\b|we\b|it\b|that\b|which\b|in\b|of\b|for\b|by\b|to\b|with\b|on\b)"
)
# Allow OCR dot-as-0/4/+/*, dropped-dot, or merged-space recovery inside a known section scope.
SCOPE_HEAD_RE = re.compile(
    r"^(The[a-z]{2,7}|Pro[a-z]{4,10}|Le[a-z]{2,5}|Cor[a-z]{4,9}|Def[a-z]{4,10}|Rem[a-z]{2,6}|Exa[a-z]{3,7})\s*"
    r"([0-9lIO][0-9lIO.,\-·∙+*]*[0-9lIO])([a-z*]?)(?=\s|[.,:;(\[]|$)",
    re.I,
)
PREFIX_KIND_MAP = {
    "the": "Theorem",
    "pro": "Proposition",
    "le": "Lemma",
    "cor": "Corollary",
    "def": "Definition",
    "rem": "Remark",
    "exa": "Example",
}

# Mentions in body prose (allow sentence-ending period, reject .digit)
KIND_MENTION_RE = re.compile(
    rf"\b(?P<kind>{KIND_PAT})\s+(?P<num>\d+(?:\.\d+)+)(?!\d|\.\d)",
    re.I,
)
# Trailing continuation items in plural/grouped lists:
#   "Propositions 1.4.2 (iii) and 1.5.13 (i)" or "Theorems 2.5.6, 2.7.4"
GROUP_CONT_RE = re.compile(
    r"^\s*(?:\([ivxlcdm0-9]+\)\s*)?(?:,|and\b|or\b|&)\s*(?P<num>\d+(?:\.\d+)+)(?!\d|\.\d)",
    re.I,
)
# Bare 3-level references such as "By 1.1.4 and 1.1.5."
BARE_3LEVEL_RE = re.compile(r"(?<![A-Za-z0-9.])(?P<num>\d+\.\d+\.\d+)(?![A-Za-z0-9]|\.\d)")
# Section / Chapter references
SEC_MENTION_RE = re.compile(
    r"\b(?P<kind>Sections?|Chapters?)\s+(?P<num>\d+(?:\.\d+)*)(?!\d|\.\d)|§\s*(?P<snum>\d+(?:\.\d+)*)(?!\d|\.\d)",
    re.I,
)
# External-book citation guards around a mention
EXT_BEFORE_RE = re.compile(r"\[[A-Za-z][^\]]{1,40}\]\s*(?:(?:Chapter|Section|Theorem|Proposition|Lemma|Corollary|Exercise)\s*)?$", re.I)
EXT_AFTER_RE = re.compile(r"^\s*(?:(?:\([ivxlcdm0-9]+\)\s*)?(?:,|and\b|or\b)\s*\d+(?:\.\d+)*\s*)*(?:in|of)\s*\[[A-Za-z][^\]]{1,40}\]", re.I)


def _norm_ocr_digits(token: str) -> str:
    return token.translate(str.maketrans({"I": "1", "l": "1", "O": "0"}))


def _norm_num_strict(raw: str) -> str | None:
    s = _norm_ocr_digits(raw)
    parts = [p for p in re.split(r"[.,\-·∙\s]+", s) if p]
    if len(parts) < 2 or not all(p.isdigit() for p in parts):
        return None
    return ".".join(str(int(p)) for p in parts)


def _recover_scoped_num(raw: str, sec_scope: str) -> str | None:
    """Recover an OCR-garbled 3-level heading number inside a known section c.s."""
    if not sec_scope or "." not in sec_scope:
        return None
    c_str, s_str = sec_scope.split(".", 1)
    cleaned = _norm_ocr_digits(raw)
    # 1) Direct separator normalization including +, *, -
    parts = [p for p in re.split(r"[.,\-·∙+*\s]+", cleaned) if p]
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        if str(int(parts[0])) == c_str and str(int(parts[1])) == s_str:
            return f"{c_str}.{s_str}.{int(parts[2])}"
    # 2) OCR read a dot as '0' or '4' or dropped a dot: e.g. 103.23 -> 1.3.23, 1.3010 -> 1.3.10, 1.321 -> 1.3.21
    patterns = [
        rf"^{re.escape(c_str)}[.,04+*\-]?{re.escape(s_str)}[.,04+*\-](\d{{1,2}})$",
        rf"^{re.escape(c_str)}[.,]{re.escape(s_str)}(\d{{1,2}})$",
        rf"^{re.escape(c_str)}{re.escape(s_str)}[.,](\d{{1,2}})$",
    ]
    for pat in patterns:
        m = re.match(pat, cleaned)
        if m:
            k = int(m.group(1))
            if 1 <= k <= 99:
                return f"{c_str}.{s_str}.{k}"
    return None


def read_winocr_words(words_path: Path, page_base: int = 1) -> dict[int, list[tuple[str, tuple[float, float, float, float]]]]:
    """Read a WinOCR -Words dump into {1-based page: [(text, (x0,y0,x1,y1)), ...]} in PDF points."""
    pages: dict[int, list[tuple[str, tuple[float, float, float, float]]]] = collections.defaultdict(list)
    with words_path.open(encoding="utf-8-sig") as fh:
        header = parse_header(fh.readline().strip())
        if not header or header["dpi"] * header["scale"] <= 0:
            raise ValueError("WinOCR -Words file missing valid #dpi=...;scale=... header")
        scale = 72.0 / (header["dpi"] * header["scale"])
        cur_p1: int | None = None
        for line in fh:
            if line.startswith("#####"):
                m = re.search(r"page_(\d+)\.png", line)
                if m:
                    num = int(m.group(1))
                    cur_p1 = num if page_base == 1 else num + 1
                else:
                    cur_p1 = None
                continue
            if cur_p1 is None:
                continue
            parts = line.rstrip("\r\n").split("\t", 4)
            if len(parts) < 5:
                continue
            y, x0, x1, h, raw = parts
            y0_pt = int(y) * scale
            x0_pt = int(x0) * scale
            x1_pt = int(x1) * scale
            y1_pt = (int(y) + int(h)) * scale
            text = unicodedata.normalize("NFKC", raw).strip()
            if text and x1_pt > x0_pt and y1_pt > y0_pt:
                pages[cur_p1].append((text, (x0_pt, y0_pt, x1_pt, y1_pt)))
    return pages


def build_visual_rows(
    words: list[tuple[str, tuple[float, float, float, float]]],
    baseline_pt: float = 4.5,
) -> list[dict]:
    """Cluster words into visual lines while preserving exact per-word character spans and boxes."""
    ordered = sorted(words, key=lambda w: ((w[1][1] + w[1][3]) * 0.5, w[1][0]))
    bins: list[list] = []
    for text, box in ordered:
        yc = (box[1] + box[3]) * 0.5
        placed = False
        for bn in reversed(bins):
            if abs(yc - bn[0]) <= baseline_pt:
                bn[1].append((text, box))
                placed = True
                break
        if not placed:
            bins.append([yc, [(text, box)]])

    rows = []
    for _, ws in bins:
        ws.sort(key=lambda w: w[1][0])
        parts = []
        word_spans = []  # (char_start, char_end, text, box)
        pos = 0
        for idx, (w_txt, w_box) in enumerate(ws):
            if idx > 0:
                parts.append(" ")
                pos += 1
            start = pos
            parts.append(w_txt)
            pos += len(w_txt)
            word_spans.append((start, pos, w_txt, w_box))
        full_text = "".join(parts)
        row_box = (
            min(w[1][0] for w in ws),
            min(w[1][1] for w in ws),
            max(w[1][2] for w in ws),
            max(w[1][3] for w in ws),
        )
        rows.append({"text": full_text, "box": row_box, "words": word_spans})
    rows.sort(key=lambda r: (r["box"][1], r["box"][0]))
    return rows


def span_rect(row: dict, a: int, b: int, max_word_gap: float = 36.0) -> tuple[float, float, float, float] | None:
    """Compute the exact union box of all words overlapping character span [a, b)."""
    boxes = [w_box for ws, we, _, w_box in row["words"] if we > a and ws < b]
    if not boxes:
        return None
    for left, right in zip(boxes, boxes[1:]):
        if right[0] - left[2] > max_word_gap:
            return None
    return (
        round(min(bx[0] for bx in boxes), 2),
        round(min(bx[1] for bx in boxes), 2),
        round(max(bx[2] for bx in boxes), 2),
        round(max(bx[3] for bx in boxes), 2),
    )


def _read_target_map(path: Path | None, page_count: int) -> dict[str, tuple[int, float]]:
    if not path:
        return {}
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    out: dict[str, tuple[int, float]] = {}
    for k, v in raw.items():
        p1, y = int(v[0]), float(v[1])
        if not (1 <= p1 <= page_count and y >= 0.0):
            raise ValueError(f"Invalid 1-based target {k}: {v!r}")
        out[str(k)] = (p1, y)
    return out


def scan_book(
    pdf_path: Path,
    words_path: Path,
    body_range: tuple[int, int],
    *,
    words_page_base: int = 1,
    sections_path: Path | None = None,
    bib_path: Path | None = None,
    shared_numbering: bool = False,
    bare_refs: bool = False,
    head_xmax: float = 130.0,
    ymin: float = 55.0,
    baseline_pt: float = 4.5,
) -> tuple[dict, dict, list[dict]]:
    """Scan WinOCR words and return (index_data, plan_data, skipped_list)."""
    with pymupdf.open(pdf_path) as doc:
        page_rects = {p.number + 1: p.rect for p in doc}
        page_count = len(doc)

    first_p, last_p = body_range
    if not (1 <= first_p <= last_p <= page_count):
        raise ValueError(f"--body {body_range} out of range 1..{page_count}")

    sections = _read_target_map(sections_path, page_count)
    bib_map = _read_target_map(bib_path, page_count)
    sec_scopes = sorted(
        (p1, y, key) for key, (p1, y) in sections.items() if "." in key
    )
    sec_positions = [(p1, y) for p1, y, _ in sec_scopes]

    def current_section(p1: int, y: float) -> str:
        idx = bisect.bisect_right(sec_positions, (p1, y)) - 1
        return sec_scopes[idx][2] if idx >= 0 else ""

    raw_words = read_winocr_words(words_path, page_base=words_page_base)
    rows_by_page = {
        p1: build_visual_rows(ws, baseline_pt=baseline_pt)
        for p1, ws in raw_words.items()
        if first_p <= p1 <= last_p
    }

    # 1. Index theorem-like headings
    targets_by_num: dict[str, dict] = {}
    targets_by_kind_num: dict[tuple[str, str], dict] = {}
    def_rows: set[tuple[int, int]] = set()

    for p1 in sorted(rows_by_page):
        for row_idx, row in enumerate(rows_by_page[p1]):
            txt = row["text"]
            x0, y0, _, _ = row["box"]
            if y0 < ymin or x0 > head_xmax:
                continue
            kind = None
            num = None
            sec = current_section(p1, y0)
            m = STRICT_HEAD_RE.match(txt)
            if m and not PROSE_AFTER_RE.match(txt[m.end():]):
                kind = ALL_KIND_MAP.get(m.group(1).lower())
                num = _norm_num_strict(m.group(2))
            if (not num or (sec and not num.startswith(sec + "."))):
                sm = SCOPE_HEAD_RE.match(txt)
                if sm and not PROSE_AFTER_RE.match(txt[sm.end():]):
                    rec = _recover_scoped_num(sm.group(2), sec)
                    if rec:
                        raw_k = sm.group(1).lower()
                        kind = ALL_KIND_MAP.get(raw_k) or PREFIX_KIND_MAP.get(raw_k[:3]) or PREFIX_KIND_MAP.get(raw_k[:2])
                        num = rec
            if kind and num:
                entry = {
                    "kind": kind,
                    "num": num,
                    "page": p1,
                    "y": round(y0, 2),
                    "x0": round(x0, 2),
                    "text": txt[:80],
                }
                if shared_numbering:
                    if num not in targets_by_num:
                        targets_by_num[num] = entry
                        def_rows.add((p1, row_idx))
                else:
                    if (kind, num) not in targets_by_kind_num:
                        targets_by_kind_num[(kind, num)] = entry
                        targets_by_num.setdefault(num, entry)
                        def_rows.add((p1, row_idx))

    # Build bibliography regex if bib_map is provided
    bib_re = None
    if bib_map:
        keys_sorted = sorted(bib_map.keys(), key=len, reverse=True)
        bib_re = re.compile(r"\[(" + "|".join(re.escape(k) for k in keys_sorted) + r")\]")

    # 2. Scan mentions
    links: list[dict] = []
    skipped: list[dict] = []
    seen_keys: set[tuple] = set()

    def add_link(
        p1: int,
        rect: tuple[float, float, float, float] | None,
        text: str,
        kind: str,
        num: str,
        target_page: int,
        target_y: float,
        target_text: str,
        how: str,
        line_text: str,
    ) -> None:
        if rect is None:
            skipped.append({"page": p1, "kind": kind, "num": num, "text": text, "why": "wide-word-gap", "line": line_text[:80]})
            return
        r = pymupdf.Rect(rect)
        pg_rect = page_rects[p1]
        if r.is_empty or r.height > 28.0 or r not in pg_rect:
            skipped.append({"page": p1, "kind": kind, "num": num, "text": text, "rect": list(rect), "why": "bad-geometry", "line": line_text[:80]})
            return
        if p1 == target_page and abs(r.y0 - target_y) < 12.0:
            return
        tok = (p1, rect, target_page, round(target_y, 2))
        if tok in seen_keys:
            return
        seen_keys.add(tok)
        links.append({
            "page": p1,
            "rect": list(rect),
            "text": text,
            "kind": kind,
            "num": num,
            "target_page": target_page,
            "target_y": round(target_y, 2),
            "target_text": target_text[:80],
            "how": how,
            "line": line_text[:90],
        })

    def resolve_result(kind: str | None, num: str) -> dict | None:
        if shared_numbering or kind is None:
            return targets_by_num.get(num)
        return targets_by_kind_num.get((kind, num)) or targets_by_num.get(num)

    for p1 in sorted(rows_by_page):
        for row_idx, row in enumerate(rows_by_page[p1]):
            txt = row["text"]
            if row["box"][1] < ymin:
                continue
            occupied: list[tuple[int, int]] = []
            is_def_row = (p1, row_idx) in def_rows

            def is_occupied(a: int, b: int) -> bool:
                return any(a < e and b > s for s, e in occupied)

            def is_external(a: int, b: int) -> bool:
                return bool(EXT_BEFORE_RE.search(txt[:a]) or EXT_AFTER_RE.match(txt[b:]))

            # A) Bibliography citations
            if bib_re is not None:
                for bm in bib_re.finditer(txt):
                    a, b = bm.span()
                    if is_occupied(a, b):
                        continue
                    key = bm.group(1)
                    tp, ty = bib_map[key]
                    rect = span_rect(row, a, b)
                    add_link(p1, rect, bm.group(0), "Bibliography", key, tp, ty, f"[{key}]", "bib-bracket", txt)
                    occupied.append((a, b))

            # B) Kind + number mentions (+ plural/grouped continuations)
            for km in KIND_MENTION_RE.finditer(txt):
                a, b = km.span()
                if is_def_row and a <= 2:
                    occupied.append((a, b))
                    continue
                if is_occupied(a, b) or is_external(a, b):
                    occupied.append((a, b))
                    continue
                raw_kind = km.group("kind").lower()
                kind = ALL_KIND_MAP[raw_kind]
                num = km.group("num")
                tgt = resolve_result(kind, num)
                if tgt:
                    rect = span_rect(row, a, b)
                    add_link(p1, rect, km.group(0), tgt["kind"], num, tgt["page"], tgt["y"], tgt["text"], "kind-num", txt)
                    occupied.append((a, b))
                else:
                    skipped.append({"page": p1, "kind": kind, "num": num, "text": km.group(0), "why": "no-target", "line": txt[:80]})
                    occupied.append((a, b))
                # Handle grouped continuations like "Propositions 1.4.2 (iii) and 1.5.13 (i)"
                pos = b
                while True:
                    cm = GROUP_CONT_RE.match(txt[pos:])
                    if not cm:
                        break
                    na = pos + cm.start("num")
                    nb = pos + cm.end("num")
                    if is_external(na, nb):
                        occupied.append((na, nb))
                        pos += cm.end()
                        continue
                    cnum = cm.group("num")
                    ctgt = resolve_result(kind, cnum)
                    if ctgt:
                        crect = span_rect(row, na, nb)
                        add_link(p1, crect, cnum, ctgt["kind"], cnum, ctgt["page"], ctgt["y"], ctgt["text"], "kind-group", txt)
                    else:
                        skipped.append({"page": p1, "kind": kind, "num": cnum, "text": cnum, "why": "no-target", "line": txt[:80]})
                    occupied.append((na, nb))
                    pos += cm.end()

            # C) Section / Chapter mentions
            if sections:
                for sm in SEC_MENTION_RE.finditer(txt):
                    a, b = sm.span()
                    if is_occupied(a, b) or is_external(a, b):
                        continue
                    if a == 0 and b == len(txt):
                        continue
                    snum = sm.group("num") or sm.group("snum")
                    if snum in sections:
                        tp, ty = sections[snum]
                        klabel = "Chapter" if "." not in snum else "Section"
                        rect = span_rect(row, a, b)
                        add_link(p1, rect, sm.group(0), klabel, snum, tp, ty, f"{klabel} {snum}", "section-ref", txt)
                        occupied.append((a, b))

            # D) Bare 3-level references (e.g. "By 1.1.4 and 1.1.5" or line-wrapped "sition 1.2.2")
            if bare_refs:
                for bm in BARE_3LEVEL_RE.finditer(txt):
                    a, b = bm.span()
                    if is_occupied(a, b) or is_external(a, b):
                        continue
                    num = bm.group("num")
                    tgt = targets_by_num.get(num)
                    if tgt:
                        rect = span_rect(row, a, b)
                        add_link(p1, rect, num, tgt["kind"], num, tgt["page"], tgt["y"], tgt["text"], "bare-3level", txt)
                        occupied.append((a, b))

    # Sequence gap summary per section (for 3-level numbering)
    by_sec: dict[str, list[int]] = collections.defaultdict(list)
    for num in targets_by_num:
        parts = num.split(".")
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            by_sec[f"{parts[0]}.{parts[1]}"].append(int(parts[2]))
    seq_gaps = {}
    for sec in sorted(by_sec):
        nums = sorted(by_sec[sec])
        miss = [i for i in range(1, max(nums) + 1) if i not in nums]
        if miss:
            seq_gaps[sec] = miss

    index_data = {
        "page_base": 1,
        "results": sorted(
            (targets_by_num.values() if shared_numbering else targets_by_kind_num.values()),
            key=lambda r: (r["page"], r["y"]),
        ),
        "sections": {k: list(v) for k, v in sections.items()},
        "bibliography": {k: list(v) for k, v in bib_map.items()},
        "sequence_gaps": seq_gaps,
    }
    plan_data = {
        "source_sha256": sha256_file(pdf_path),
        "page_base": 1,
        "targets_count": len(index_data["results"]),
        "links_count": len(links),
        "skipped_count": len(skipped),
        "by_kind": dict(collections.Counter(l["kind"] for l in links)),
        "by_how": dict(collections.Counter(l["how"] for l in links)),
        "links": links,
    }
    return index_data, plan_data, skipped


def build_pdf(
    pdf_path: Path,
    plan_path: Path,
    out_path: Path | None,
    *,
    dy: float = 6.0,
    link_border: str = "hidden",
    apply: bool = False,
) -> dict:
    """Apply reviewed cross-reference plan onto a new PDF copy with full raw /XYZ verification."""
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    expected_sha = plan.get("source_sha256")
    if expected_sha and expected_sha != sha256_file(pdf_path):
        raise ValueError("Source SHA-256 mismatch; plan is stale for this PDF")
    links = plan.get("links") or []

    if not apply:
        return {
            "mode": "dry-run",
            "planned": len(links),
            "by_kind": dict(collections.Counter(l["kind"] for l in links)),
        }

    if out_path is None:
        raise ValueError("--out is required when --apply is set")
    src_p, out_p = pdf_path.resolve(), out_path.resolve()
    if src_p == out_p:
        raise ValueError("Refusing to overwrite source PDF")
    if out_p.exists():
        raise FileExistsError(f"Output already exists: {out_p}")

    added_specs = []
    skipped_overlap = 0
    before_counts: dict[int, int] = {}
    touched: set[int] = set()

    with pymupdf.open(src_p) as doc:
        for item in links:
            p1 = int(item["page"])
            tp = int(item["target_page"])
            ty = max(0.0, float(item["target_y"]) - dy)
            if not (1 <= p1 <= len(doc) and 1 <= tp <= len(doc)):
                raise ValueError(f"Link page out of bounds: {item!r}")
            src_pg = doc[p1 - 1]
            dst_pg = doc[tp - 1]
            if src_pg.rotation or dst_pg.rotation:
                raise ValueError(f"Unsupported rotated page in link: {item!r}")
            rect = pymupdf.Rect(item["rect"])
            if rect.is_empty or rect not in src_pg.rect:
                continue
            if p1 - 1 not in before_counts:
                before_counts[p1 - 1] = len(src_pg.get_links())
            existing = [l["from"] for l in src_pg.get_links()]
            if any(rect.intersects(r) for r in existing):
                skipped_overlap += 1
                continue
            src_pg.insert_link({
                "kind": pymupdf.LINK_GOTO,
                "from": rect,
                "page": tp - 1,
                "to": pymupdf.Point(0.0, ty),
                "zoom": 0,
            })
            touched.add(p1 - 1)
            added_specs.append((p1, list(rect), tp, ty))
        raw_data = doc.tobytes()

    with pymupdf.open(stream=raw_data, filetype="pdf") as styled:
        for p0 in sorted(touched):
            pg_links = styled[p0].get_links()
            for l in pg_links[before_counts[p0]:]:
                lx = l["xref"]
                if link_border == "red":
                    styled.xref_set_key(lx, "Border", "[0 0 0.65]")
                    styled.xref_set_key(lx, "BS", "<< /Type /Border /W 0.65 /S /S >>")
                    styled.xref_set_key(lx, "C", "[1 0 0]")
                else:
                    styled.xref_set_key(lx, "Border", "[0 0 0]")
                    styled.xref_set_key(lx, "BS", "<< /Type /Border /W 0 /S /S >>")
        data = styled.tobytes(deflate=True)

    # Reopen and verify navigation, content immutability, and every raw /XYZ landing
    max_y_err = 0.0
    with pymupdf.open(src_p) as orig, pymupdf.open(stream=data, filetype="pdf") as check:
        if orig.get_toc(False) != check.get_toc(False) or orig.get_page_labels() != check.get_page_labels():
            raise ValueError("Navigation (outline or page labels) changed unexpectedly")
        by_page: dict[int, list] = {}
        for p0 in touched:
            if orig[p0].read_contents() != check[p0].read_contents():
                raise ValueError(f"Content stream changed on page {p0 + 1}")
            b_n = len(orig[p0].get_links())
            pg_links = check[p0].get_links()
            by_page[p0 + 1] = pg_links[b_n:]
        idx_per_page = {p: 0 for p in by_page}
        for p1, box, tp, ty in added_specs:
            l = by_page[p1][idx_per_page[p1]]
            idx_per_page[p1] += 1
            if l["page"] + 1 != tp:
                raise ValueError(f"Target page mismatch on page {p1}")
            res = resolve_raw_dest(check, l["xref"])
            if res["top"] is None:
                raise ValueError(f"Missing raw /XYZ top on page {p1} xref={l['xref']}")
            actual_y = pdf_top_to_view_y(check[tp - 1], res["top"])
            err = abs(actual_y - ty)
            max_y_err = max(max_y_err, err)
            if err > 0.25:
                raise ValueError(f"Raw /XYZ landing mismatch on page {p1}: expected {ty}, got {actual_y}")

    atomic_write_bytes(out_p, data, exclusive=True)
    return {
        "mode": "apply",
        "written": len(added_specs),
        "skipped_overlap": skipped_overlap,
        "max_y_err_pt": round(max_y_err, 5),
        "out": str(out_p),
    }


def audit_pdf(pdf_path: Path, plan_path: Path, words_path: Path, words_page_base: int = 1) -> dict:
    """Verify written links in pdf_path against plan and WinOCR word boxes."""
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    raw_words = read_winocr_words(words_path, page_base=words_page_base)
    ok_rect = 0
    bad_rect = 0
    total_goto = 0
    bad_dest = 0
    with pymupdf.open(pdf_path) as doc:
        for pg in doc:
            p1 = pg.number + 1
            p_words = raw_words.get(p1, [])
            for l in pg.get_links():
                if l["kind"] != pymupdf.LINK_GOTO:
                    continue
                total_goto += 1
                res = resolve_raw_dest(doc, l["xref"])
                if res["top"] is None:
                    bad_dest += 1
                r = l["from"]
                if p_words:
                    hit = any(r.intersects(pymupdf.Rect(wb)) for _, wb in p_words)
                    if hit:
                        ok_rect += 1
                    else:
                        bad_rect += 1
    return {
        "total_goto": total_goto,
        "planned": len(plan.get("links") or []),
        "bad_dest": bad_dest,
        "ocr_overlap_ok": ok_rect,
        "ocr_overlap_miss": bad_rect,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("scan", help="Scan WinOCR -Words dump and draft cross-reference plan")
    ps.add_argument("--pdf", type=Path, required=True)
    ps.add_argument("--words", type=Path, required=True)
    ps.add_argument("--words-page-base", type=int, choices=(0, 1), default=1)
    ps.add_argument("--body", nargs=2, type=int, required=True, metavar=("FIRST", "LAST"))
    ps.add_argument("--sections", type=Path, help="1-based section map JSON: {\"1.1\": [page1, y_pt]}")
    ps.add_argument("--bibliography-map", type=Path, help="1-based bibliography map JSON")
    ps.add_argument("--shared-numbering", action="store_true")
    ps.add_argument("--bare-refs", action="store_true")
    ps.add_argument("--head-xmax", type=float, default=130.0)
    ps.add_argument("--ymin", type=float, default=55.0)
    ps.add_argument("--baseline-pt", type=float, default=4.5)
    ps.add_argument("--index", type=Path, required=True)
    ps.add_argument("--report", type=Path, required=True)
    ps.add_argument("--skipped", type=Path, required=True)

    pb = sub.add_parser("build", help="Dry-run or apply reviewed plan onto a new PDF copy")
    pb.add_argument("--pdf", type=Path, required=True)
    pb.add_argument("--plan", type=Path, required=True)
    pb.add_argument("--out", type=Path)
    pb.add_argument("--dy", type=float, default=6.0)
    pb.add_argument("--link-border", choices=("hidden", "red"), default="hidden")
    mode = pb.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")

    pa = sub.add_parser("audit", help="Audit written links against plan and WinOCR words")
    pa.add_argument("--pdf", type=Path, required=True)
    pa.add_argument("--plan", type=Path, required=True)
    pa.add_argument("--words", type=Path, required=True)
    pa.add_argument("--words-page-base", type=int, choices=(0, 1), default=1)

    args = ap.parse_args()
    if args.cmd == "scan":
        idx, plan, sk = scan_book(
            args.pdf,
            args.words,
            tuple(args.body),
            words_page_base=args.words_page_base,
            sections_path=args.sections,
            bib_path=args.bibliography_map,
            shared_numbering=args.shared_numbering,
            bare_refs=args.bare_refs,
            head_xmax=args.head_xmax,
            ymin=args.ymin,
            baseline_pt=args.baseline_pt,
        )
        atomic_write_json(args.index, idx, exclusive=False)
        atomic_write_json(args.report, plan, exclusive=False)
        atomic_write_json(args.skipped, sk, exclusive=False)
        print(f"targets={plan['targets_count']} links={plan['links_count']} skipped={plan['skipped_count']}")
        print(f"by_kind={plan['by_kind']} by_how={plan['by_how']}")
        if idx["sequence_gaps"]:
            print(f"sequence_gaps={idx['sequence_gaps']}")
    elif args.cmd == "build":
        res = build_pdf(
            args.pdf,
            args.plan,
            args.out,
            dy=args.dy,
            link_border=args.link_border,
            apply=args.apply,
        )
        print(json.dumps(res, ensure_ascii=False))
    else:
        res = audit_pdf(args.pdf, args.plan, args.words, words_page_base=args.words_page_base)
        print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
