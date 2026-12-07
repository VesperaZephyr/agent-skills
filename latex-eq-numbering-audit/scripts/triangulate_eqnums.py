#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Four-way equation-sequence triangulation: PaddleOCR-JSON x MinerU-md x PDF text layer x LaTeX simulation.

Usage:
    python triangulate_eqnums.py [--root .] [--strong]
"""
import argparse
import collections
import json
import os
import re
import sys

DIGITS = re.compile(r"^\d+$")
PRIMED = re.compile(r"^\d+['\u2032\u2019]*$")
ROMAN = re.compile(r"^(?=[ivxlcdm]+$)[ivxlcdm]{1,8}$", re.I)
FW = str.maketrans("（）", "()")
JUNK = re.compile(r"[^\d'ivxlcdm]", re.I)


def load_json_src(root: str, path: str):
    with open(os.path.join(root, path), encoding="utf-8") as f:
        d = json.load(f)
    out = collections.OrderedDict()
    for s in d["sections"]:
        out.setdefault(s["key"], [])
        out[s["key"]] += [t["num"] for t in s["tags"]]
    return out


def load_flat(root: str, path: str):
    with open(os.path.join(root, path), encoding="utf-8") as f:
        d = json.load(f)
    out = collections.OrderedDict()
    for s in d:
        out.setdefault(s["key"], [])
        out[s["key"]] += list(s.get("tags") or [])
    return out


def load_ours(root: str, path: str):
    with open(os.path.join(root, path), encoding="utf-8") as f:
        d = json.load(f)
    out = collections.OrderedDict()
    for s in d:
        k = "%s.%s" % (s["chap"], "0" if s["sec"] is None else s["sec"])
        out.setdefault(k, [])
        out[k].append(s["num"])
    return out


def load_layer(root: str, path: str):
    full = os.path.join(root, path)
    if not os.path.exists(full):
        return {}
    with open(full, encoding="utf-8") as f:
        d = json.load(f)
    out = {}
    for s in d:
        k = s["key"]
        out[k] = max(out.get(k, 0), s.get("max", 0))
    return out


def clean(t: str) -> str:
    s = t.translate(FW).strip()
    s = s.strip("()").strip()
    s = JUNK.sub("", s)
    return s


def stats(tags):
    """Return (max_arabic, n_arabic, romans). Primed Arabic like `3'` counts as Arabic."""
    a, r = [], []
    for t in tags:
        s = clean(str(t))
        if not s:
            continue
        if DIGITS.match(s):
            a.append(int(s))
        elif PRIMED.match(s):
            a.append(int(re.match(r"\d+", s).group(0)))
        elif ROMAN.match(s):
            r.append(s)
    return (max(a) if a else 0), len(a), r


def triangulate(j, m, o, layer):
    keys = sorted(
        set(j) | set(m) | set(o),
        key=lambda k: (k.split(".")[0], int(k.split(".")[1]) if k.split(".")[1].isdigit() else 0),
    )
    rows = []
    for k in keys:
        jm, jn, jr = stats(j.get(k, []))
        mm, mn, mr = stats(m.get(k, []))
        om, on, _ = stats(o.get(k, []))
        lm = layer.get(k, 0)

        votes = {a: b for a, b in {"json": jm, "mineru": mm, "layer": lm}.items() if b > 0}
        agree = [a for a, b in votes.items() if b == om]
        differ = [a for a, b in votes.items() if b != om]
        if not votes:
            verdict = "ours-only" if om else "n/a"
        elif not differ:
            verdict = "agree"
        elif not agree and len({votes[a] for a in differ}) == 1:
            verdict = "CONFLICT"
        elif votes.get("layer") == om:
            verdict = "layer-ok"
        elif "layer" in votes:
            verdict = "layer-diff"
        else:
            verdict = "unresolved"
        rows.append(
            {
                "key": k,
                "json": jm,
                "mineru": mm,
                "layer": lm,
                "ours": om,
                "json_n": jn,
                "mineru_n": mn,
                "ours_n": on,
                "romans": sorted(set(jr) | set(mr)),
                "verdict": verdict,
            }
        )
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=".",
        help="Project directory containing _orig_struct.json / _mineru_eqseq.json / _ours_eqseq.json",
    )
    parser.add_argument(
        "--strong",
        action="store_true",
        help="Print only CONFLICT / layer-diff / unresolved buckets",
    )
    args = parser.parse_args(argv)

    j = load_json_src(args.root, "_orig_struct.json")
    m = load_flat(args.root, "_mineru_eqseq.json")
    o = load_ours(args.root, "_ours_eqseq.json")
    layer = load_layer(args.root, "_textlayer_eqseq.json")

    rows = triangulate(j, m, o, layer)
    order = ["CONFLICT", "layer-diff", "unresolved", "layer-ok", "ours-only", "agree", "n/a"]
    buckets = collections.OrderedDict((v, []) for v in order)
    for r in rows:
        buckets.setdefault(r["verdict"], []).append(r)

    def show(title, rs):
        print(f"===== {title} ({len(rs)}) =====")
        if not rs:
            print("  (none)\n")
            return
        print("  %-9s %6s %7s %6s %6s   %s" % ("key", "JSON", "MinerU", "LAYER", "OURS", "delta(JSON-OURS)"))
        for r in rs:
            d = r["json"] - r["ours"]
            print("  %-9s %6s %7s %6s %6s   %+d" % (r["key"], r["json"], r["mineru"], r["layer"], r["ours"], d))
        print()

    show("CONFLICT (all available sources disagree with ours)", buckets["CONFLICT"])
    show("layer-diff (text layer disagrees with ours)", buckets["layer-diff"])
    show("unresolved (no text layer and OCR sources disagree)", buckets["unresolved"])
    if not args.strong:
        show("layer-ok (text layer confirms ours)", buckets["layer-ok"])
        show("agree", buckets["agree"])
        show("n/a / ours-only", buckets["n/a"] + buckets["ours-only"])

    with open(os.path.join(args.root, "_eq_triangulate.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
