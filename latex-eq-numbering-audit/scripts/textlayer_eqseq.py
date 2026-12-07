#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fourth independent source: right-margin equation tags from the PDF text layer.

Assigns right-margin tags across the global reading stream, splitting boundary
pages at the first Arabic `(1)` to avoid start-page contamination from the
previous section.

Usage:
    python textlayer_eqseq.py --pdf <orig.pdf> [--root .] [--folio-offset 0]
                              [--xmin 352] [--gap-min 8] [--json] [SECTION_KEY]
"""
import argparse
import collections
import json
import os
import re
import sys

TAG = re.compile(
    r"^\((\d{1,3}|[ivxlcdmIVXLCDM]{1,6})"
    r"(['\u2032\u2033\u2019\u201d\x22]{0,3})[)\]}]"
    r"(['\u2032\u2033\u2019\u201d\x22]{0,3})[.,]?$"
)
ROMAN = re.compile(r"^[ivxlcdm]+$")
OUT_JSON = "_textlayer_eqseq.json"


def normalize(raw: str):
    """Normalize OCR equation tags (e.g., `(I)''` or `(1'')` -> `(1, 2)`).

    Returns (value, num_primes) where value is int (Arabic) or lowercase Roman str.
    """
    m = TAG.match(raw.replace(" ", ""))
    if not m:
        return None
    body, primes = m.group(1), m.group(2) + m.group(3)
    np_ = len(primes)
    if body.isdigit():
        return int(body), np_
    if ROMAN.match(body):
        return body, np_
    up = body.upper()
    if up == "I":
        return 1, np_
    return up.lower(), np_


def page_tags(pg, xmin: float = 352.0, gap_min: float = 8.0):
    """Return right-margin equation tags on a single PyMuPDF page, sorted top->bottom."""
    words = [w for w in pg.get_text("words") if 60 < w[1] < pg.rect.height - 40]
    words.sort(key=lambda w: (round(w[1] / 3.0), w[0]))
    lines = []
    for w in words:
        if lines and abs(lines[-1][0][1] - w[1]) < 4:
            lines[-1].append(w)
        else:
            lines.append([w])
    out = []
    for ln in lines:
        ln.sort(key=lambda w: w[0])
        for i, w in enumerate(ln):
            x0, y0, txt = w[0], w[1], w[4]
            if x0 < xmin or len(txt) > 7:
                continue
            v = normalize(txt)
            if v is None:
                continue
            if i > 0:
                prev_x1 = ln[i - 1][2]
                if (x0 - prev_x1) < gap_min:
                    continue
            out.append({"y": round(y0, 1), "raw": txt, "val": v[0], "np": v[1]})
    out.sort(key=lambda d: d["y"])
    return out


def section_bounds(secs):
    bounds = []
    for i, s in enumerate(secs):
        end = None
        for s2 in secs[i + 1 :]:
            if s2["kind"] in ("chapter", "section"):
                end = s2["start_page"]
                break
        bounds.append((s["key"], s["start_page"], end))
    return bounds


def build_assignment(doc, secs, xmin: float = 352.0, gap_min: float = 8.0):
    start_map = collections.OrderedDict()
    for s in secs:
        p = s["start_page"]
        if p not in start_map or s["kind"] in ("chapter", "section"):
            if start_map.get(p) is None or s["kind"] in ("chapter", "section"):
                start_map[p] = s["key"]
    n = len(doc)
    per_key = collections.defaultdict(list)
    cur = None
    for pi in range(n):
        tags = page_tags(doc[pi], xmin=xmin, gap_min=gap_min)
        if not tags:
            if pi in start_map:
                cur = start_map[pi]
            continue
        if pi in start_map:
            k = start_map[pi]
            split = None
            for j, t in enumerate(tags):
                if t["val"] == 1 and t["np"] == 0:
                    split = j
                    break
            if split is None:
                if cur:
                    per_key[cur] += tags
            else:
                if cur:
                    per_key[cur] += tags[:split]
                per_key[k] += tags[split:]
            cur = k
        else:
            if cur:
                per_key[cur] += tags
    return per_key


def per_key_max(tags):
    arab, rom = [], set()
    for t in tags:
        if isinstance(t["val"], int):
            arab.append(t["val"])
        else:
            rom.add(t["val"])
    return (max(arab) if arab else 0), len(arab), sorted(rom)


def ours_map(root: str):
    with open(os.path.join(root, "_ours_eqseq.json"), encoding="utf-8") as f:
        d = json.load(f)
    out = collections.defaultdict(list)
    for e in d:
        k = "%s.%s" % (e["chap"], "0" if e["sec"] is None else e["sec"])
        out[k].append(e["num"])
    return out


def load_struct(root: str):
    with open(os.path.join(root, "_orig_struct.json"), encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdf",
        default=os.environ.get("ORIG_PDF"),
        help="Path to the original book PDF (or set ORIG_PDF env var)",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="Project directory containing _orig_struct.json and _ours_eqseq.json (default: .)",
    )
    parser.add_argument("--folio-offset", type=int, default=0)
    parser.add_argument("--xmin", type=float, default=352.0)
    parser.add_argument("--gap-min", type=float, default=8.0)
    parser.add_argument("--json", action="store_true", help="Write _textlayer_eqseq.json")
    parser.add_argument("section", nargs="?", help="Optional single section key (e.g. VIII.5)")
    args = parser.parse_args(argv)
    if not args.pdf:
        parser.error("provide --pdf <orig.pdf> or set ORIG_PDF")

    import pymupdf

    st = load_struct(args.root)
    secs = st["sections"]
    doc = pymupdf.open(args.pdf)
    per_key = build_assignment(doc, secs, xmin=args.xmin, gap_min=args.gap_min)
    ours = ours_map(args.root)

    if args.section and not args.json:
        key = args.section
        got = per_key.get(key, [])
        print(f"===== {key}  right-margin text-layer tags =====")
        print("  max=%s  tags=%s" % (per_key_max(got)[0], " ".join(str(t["val"]) for t in got)))
        o = ours.get(key, [])
        nums = [int(x) for x in o if str(x).isdigit()]
        print("  ours max=%s" % (max(nums) if nums else 0))
        print()
        sec = next((s for s in secs if s["key"] == key), None)
        if sec:
            for pi in range(sec["start_page"], min(sec["start_page"] + 6, len(doc))):
                tg = page_tags(doc[pi], xmin=args.xmin, gap_min=args.gap_min)
                print(
                    "  idx %d (folio %s): %s"
                    % (pi, pi - args.folio_offset, " ".join(t["raw"] for t in tg) or "(none)")
                )
        return 0

    rows = []
    print("%-10s %6s %6s %6s   %s" % ("key", "LAYER", "OURS", "diff", "tags"))
    seen = set()
    for key, _, _ in section_bounds(secs):
        if key in seen:
            continue
        seen.add(key)
        got = per_key.get(key, [])
        mx, na, rom = per_key_max(got)
        mine = [int(x) for x in ours.get(key, []) if str(x).isdigit()]
        omx = max(mine) if mine else 0
        seq = [str(t["val"]) for t in got]
        flag = "" if mx == omx else "  <<<"
        print("%-10s %6s %6s %6s   %s%s" % (key, mx, omx, mx - omx, " ".join(seq[:30]), flag))
        rows.append(
            {"key": key, "max": mx, "n": na, "romans": rom, "ours": omx, "tags": seq}
        )

    with open(os.path.join(args.root, OUT_JSON), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

    mm = [r for r in rows if r["max"] != r["ours"]]
    print()
    print("mismatch sections: %d / %d" % (len(mm), len(rows)))
    for r in mm:
        print("   %-9s LAYER=%-3s OURS=%-3s" % (r["key"], r["max"], r["ours"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
