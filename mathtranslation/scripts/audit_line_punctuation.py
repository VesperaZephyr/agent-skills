#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit rendered PDF pages for line-start and line-end punctuation prohibition.

Half-width punctuation in Chinese XeLaTeX (`, . ; : ! ? ) ]` after inline math,
cross-references, or emphasis macros) can wrap onto the start of the next line
even when the TeX source looks clean. This script inspects the rendered PDF
directly by clustering text spans on shared baselines (preserving multi-column
splits via horizontal gap) and reporting candidate line-initial closing
punctuation and line-final opening punctuation.

Output is a candidate inventory for visual and TeX-level verification; do not
treat text-extraction fragments or formula displays as automatic errors.

Usage:
  python audit_line_punctuation.py main.pdf --out line_punct.tsv
  python audit_line_punctuation.py main.pdf --pages 1-50 --json out.json --strict
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError as exc:
        raise SystemExit("Install PyMuPDF: python -m pip install pymupdf") from exc


FORBIDDEN_BOL = set(",.;:!?)]}’”，。；：！？）】、》」』")
FORBIDDEN_EOL = set("([{‘“（【《「『")
TOC_LEADER_RE = re.compile(r"^(?:\.\s*){3,}")
DECIMAL_RE = re.compile(r"^\.\d+")
ELLIPSIS_RE = re.compile(r"^(?:\.\.\.|…)")
CJK_RE = re.compile(r"[\u3400-\u9fff]")
# Legacy TeX math-encoding fonts where PDF ToUnicode maps `(`, `)`, `\omega`, etc. to `.`, `/`, `!`.
MATH_ENCODING_FONT_RE = re.compile(
    r"(?:^|[+-])(?:MT2|MTEX|MTSY|MTMI|RMTMI|CMMI|CMSY|CMEX|MSAM|MSBM|EUFM|RSFS|WASY|LASY)",
    re.I,
)


def parse_pages(spec: str | None, total: int) -> list[int]:
    if not spec:
        return list(range(1, total + 1))
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = (int(x) for x in part.split("-", 1))
            if lo < 1 or hi > total or lo > hi:
                raise ValueError(f"page range {part!r} outside 1..{total}")
            pages.extend(range(lo, hi + 1))
        else:
            p = int(part)
            if not 1 <= p <= total:
                raise ValueError(f"page {p} outside 1..{total}")
            pages.append(p)
    return pages


def cluster_visual_lines(page, baseline_tol: float = 1.8, col_gap: float = 28.0):
    """Group PDF text spans into visual lines on shared baselines, keeping columns separate."""
    raw_runs = []
    for block in page.get_text("dict", flags=0)["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line.get("spans", []) if s.get("text", "").strip()]
            if not spans:
                continue
            for s in spans:
                text = s["text"]
                if not text.strip():
                    continue
                x0, y0, x1, y1 = s["bbox"]
                y_base = s.get("origin", (x0, y1))[1]
                raw_runs.append({
                    "x0": float(x0),
                    "y0": float(y0),
                    "x1": float(x1),
                    "y1": float(y1),
                    "baseline": float(y_base),
                    "text": text,
                    "font": s.get("font", ""),
                    "size": float(s.get("size", 0.0)),
                })

    raw_runs.sort(key=lambda r: (round(r["baseline"], 1), r["x0"]))
    baseline_groups: list[list[dict]] = []
    for run in raw_runs:
        if baseline_groups and abs(baseline_groups[-1][0]["baseline"] - run["baseline"]) <= baseline_tol:
            baseline_groups[-1].append(run)
        else:
            baseline_groups.append([run])

    visual_lines = []
    for grp in baseline_groups:
        grp.sort(key=lambda r: r["x0"])
        # Split multi-column entries (e.g., two-column index or TOC page numbers) by large gap.
        sublines: list[list[dict]] = [[grp[0]]]
        for run in grp[1:]:
            prev_x1 = max(r["x1"] for r in sublines[-1])
            if run["x0"] - prev_x1 > col_gap:
                sublines.append([run])
            else:
                sublines[-1].append(run)
        for sub in sublines:
            joined = "".join(r["text"] for r in sub).strip()
            if not joined:
                continue
            visual_lines.append({
                "x0": min(r["x0"] for r in sub),
                "x1": max(r["x1"] for r in sub),
                "y0": min(r["y0"] for r in sub),
                "y1": max(r["y1"] for r in sub),
                "baseline": sum(r["baseline"] for r in sub) / len(sub),
                "text": joined,
                "first_font": sub[0]["font"],
                "last_font": sub[-1]["font"],
            })
    return visual_lines, raw_runs


def _has_left_neighbor(vl, raw_runs, gap_limit: float = 24.0) -> bool:
    """True if any span (e.g. tall inline math or subscript) sits immediately left on the same visual line."""
    x0, y0, y1 = vl["x0"], vl["y0"], vl["y1"]
    for r in raw_runs:
        if r["x0"] >= x0 - 0.5:
            continue
        if r["x1"] <= x0 + 1.5 and (x0 - r["x1"]) <= gap_limit:
            if min(y1, r["y1"]) - max(y0, r["y0"]) > 0.5:
                return True
    return False


def _has_right_neighbor(vl, raw_runs, gap_limit: float = 24.0) -> bool:
    """True if any span sits immediately right on the same visual line."""
    x1, y0, y1 = vl["x1"], vl["y0"], vl["y1"]
    for r in raw_runs:
        if r["x1"] <= x1 + 0.5:
            continue
        if r["x0"] >= x1 - 1.5 and (r["x0"] - x1) <= gap_limit:
            if min(y1, r["y1"]) - max(y0, r["y0"]) > 0.5:
                return True
    return False


def audit_pdf(
    pdf_path: Path,
    pages_spec: str | None = None,
    check_eol: bool = True,
    margin_guard: float = 20.0,
    baseline_tol: float = 1.8,
    col_gap: float = 28.0,
):
    candidates = []
    fonts = collections.Counter()
    with fitz.open(str(pdf_path)) as doc:
        page_nums = parse_pages(pages_spec, len(doc))
        total_pages = len(doc)
        for pno in page_nums:
            page = doc[pno - 1]
            pw = page.rect.width
            vlines, raw_runs = cluster_visual_lines(page, baseline_tol=baseline_tol, col_gap=col_gap)
            for vl in vlines:
                fonts[vl["first_font"]] += 1
                t = vl["text"]
                if not t:
                    continue
                x0, x1, base = vl["x0"], vl["x1"], vl["baseline"]
                if x0 < margin_guard or x1 > pw - margin_guard:
                    continue

                # 1) Line-initial closing punctuation check
                ch0 = t[0]
                if ch0 in FORBIDDEN_BOL and not MATH_ENCODING_FONT_RE.search(vl["first_font"]):
                    if TOC_LEADER_RE.match(t) or DECIMAL_RE.match(t) or ELLIPSIS_RE.match(t):
                        pass
                    elif _has_left_neighbor(vl, raw_runs):
                        pass
                    else:
                        has_cjk = bool(CJK_RE.search(t[1:]))
                        near_left = x0 < pw * 0.28
                        if has_cjk or near_left:
                            candidates.append({
                                "pdf_page": pno,
                                "kind": "bol",
                                "char": ch0,
                                "x": round(x0, 2),
                                "baseline": round(base, 2),
                                "text": t[:120],
                                "font": vl["first_font"],
                                "classification": "prose-candidate" if has_cjk else "inspect-formula-or-index",
                            })

                # 2) Line-final opening punctuation check
                if check_eol:
                    ch_end = t[-1]
                    if ch_end in FORBIDDEN_EOL and len(t) >= 2 and not MATH_ENCODING_FONT_RE.search(vl["last_font"]):
                        if not _has_right_neighbor(vl, raw_runs):
                            has_cjk = bool(CJK_RE.search(t[:-1]))
                            near_right = x1 > pw * 0.65
                            if has_cjk or near_right:
                                candidates.append({
                                    "pdf_page": pno,
                                    "kind": "eol",
                                    "char": ch_end,
                                    "x": round(x1, 2),
                                    "baseline": round(base, 2),
                                    "text": t[-120:],
                                    "font": vl["last_font"],
                                    "classification": "prose-candidate" if has_cjk else "inspect-formula-or-index",
                                })

    return {
        "pdf": str(pdf_path),
        "total_pages": total_pages,
        "checked_pages": len(page_nums),
        "candidates": candidates,
        "prose_candidates": sum(1 for c in candidates if c["classification"] == "prose-candidate"),
        "top_fonts": fonts.most_common(15),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf", type=Path, help="Compiled PDF to inspect")
    ap.add_argument("--pages", help="Optional 1-based page list/range, e.g. 1-50,72")
    ap.add_argument("--out", type=Path, help="Write TSV candidate table to this path")
    ap.add_argument("--json", dest="json_out", type=Path, help="Write full JSON report")
    ap.add_argument("--no-eol", action="store_true", help="Skip line-final opening punctuation checks")
    ap.add_argument("--baseline-tol", type=float, default=1.8, help="Baseline clustering tolerance in pt (default: 1.8)")
    ap.add_argument("--col-gap", type=float, default=28.0, help="Horizontal gap in pt to split columns (default: 28)")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if any prose-candidate is found")
    args = ap.parse_args(argv)

    if not args.pdf.is_file():
        ap.error(f"PDF not found: {args.pdf}")

    report = audit_pdf(
        args.pdf,
        pages_spec=args.pages,
        check_eol=not args.no_eol,
        baseline_tol=args.baseline_tol,
        col_gap=args.col_gap,
    )

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        fields = ["pdf_page", "kind", "char", "x", "baseline", "text", "font", "classification"]
        with args.out.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, delimiter="\t")
            w.writeheader()
            w.writerows(report["candidates"])

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    sys.stdout.reconfigure(encoding="utf-8")
    print(
        f"PDF pages={report['total_pages']} checked={report['checked_pages']} "
        f"candidates={len(report['candidates'])} prose={report['prose_candidates']}"
    )
    for c in report["candidates"][:40]:
        print(
            f"  p.{c['pdf_page']:<4d} [{c['kind']}:{c['classification']}] "
            f"x={c['x']:<6.1f} {c['char']!r}  {c['text'][:80]}"
        )
    if len(report["candidates"]) > 40:
        print(f"  ... ({len(report['candidates']) - 40} more; use --out or --json)")

    if args.strict and report["prose_candidates"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
