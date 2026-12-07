#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify flagged (chapter.section) numbering against the original PDF, section-bounded.

Self-contained replacement (no external `compare_eq_numbers` dependency).

Usage:
    python verify_sections.py --pdf <orig.pdf> [--aux main.aux]
                              [--chapters-dir chapters] [--folio-offset 0]
                              [--xmin 352] [CH.SEC ...]
"""
import argparse
import glob
import os
import re
import sys

FO = chr(92)
TAG_RE = re.compile(
    r"^\((\d{1,3}|[ivxlcdmIVXLCDM]{1,6})"
    r"(['\u2032\u2033\u2019\u201d\x22]{0,3})[)\]}][.,]?$"
)


def latex_cmd(name: str) -> str:
    return re.escape(FO + name)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def plain(s: str) -> str:
    s = re.sub(FO + FO + r"[a-zA-Z]+\s*", " ", s)
    s = re.sub(r"[{}$^_\\]", " ", s)
    s = s.replace("*", "")
    return re.sub(r"\s+", " ", s).strip()


def aux_map(aux_path: str):
    out = {}
    with open(aux_path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = re.match(
                r"\\newlabel\{(eq:[^}]*)\}\{\{([^}]*)\}\{(\d+)\}", line.strip()
            )
            if m:
                out[m.group(1)] = (m.group(2), int(m.group(3)))
    return out


def find_file(chapters_dir: str, ch: str):
    for p in sorted(glob.glob(os.path.join(chapters_dir, "*.tex"))):
        with open(p, encoding="utf-8", errors="replace") as fh:
            if "eq:" + ch + "." in fh.read():
                return p
    return None


def headings(path: str):
    """Return {section_int: title} in source order (supports \\yossection and \\section)."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        txt = fh.read()
    out = {}
    for m in re.finditer(
        latex_cmd("yossection") + r"(?:\[[^\]]*\])?\s*\{(\d+)\}\{(.*?)\}", txt, re.S
    ):
        out[int(m.group(1))] = m.group(2)
    if not out:
        idx = 0
        for m in re.finditer(
            latex_cmd("section") + r"(?:\[[^\]]*\])?\s*\{(.*?)\}", txt, re.S
        ):
            idx += 1
            out[idx] = m.group(1)
    return out


def extract_margin_tags(doc, xmin: float, pages, gap_min: float = 8.0):
    rows = []
    for pi in pages:
        if pi < 0 or pi >= doc.page_count:
            continue
        pg = doc[pi]
        words = [w for w in pg.get_text("words") if 60 < w[1] < pg.rect.height - 40]
        words.sort(key=lambda w: (round(w[1] / 3.0), w[0]))
        lines = []
        for w in words:
            if lines and abs(lines[-1][0][1] - w[1]) < 4:
                lines[-1].append(w)
            else:
                lines.append([w])
        for ln in lines:
            ln.sort(key=lambda w: w[0])
            for i, w in enumerate(ln):
                x0, _, txt = w[0], w[1], w[4]
                if x0 < xmin or len(txt) > 7:
                    continue
                if not TAG_RE.match(txt.replace(" ", "")):
                    continue
                if i > 0 and (x0 - ln[i - 1][2]) < gap_min:
                    continue
                rows.append({"page": pi + 1, "num": txt})
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdf",
        default=os.environ.get("ORIG_PDF"),
        help="Path to the original book PDF (or set ORIG_PDF env var)",
    )
    parser.add_argument("--aux", default="main.aux", help="Path to main.aux")
    parser.add_argument("--chapters-dir", default="chapters", help="Directory with .tex files")
    parser.add_argument("--folio-offset", type=int, default=0)
    parser.add_argument("--xmin", type=float, default=352.0)
    parser.add_argument("keys", nargs="+", help="Section keys to verify, e.g. VIII.5 XIII.2")
    args = parser.parse_args(argv)
    if not args.pdf:
        parser.error("provide --pdf <orig.pdf> or set ORIG_PDF")

    import pymupdf

    A = aux_map(args.aux)
    od = pymupdf.open(args.pdf)
    pages_txt = [norm(od[i].get_text()) for i in range(od.page_count)]

    def first_hit(title, frm=0):
        t = norm(plain(title))
        if not t:
            return None
        for i in range(frm, od.page_count):
            if t in pages_txt[i]:
                return i
        return None

    for key in args.keys:
        ch, sec = key.split(".", 1)
        path = find_file(args.chapters_dir, ch)
        print("=" * 74)
        if not path:
            print(f"{key}   (no source file)")
            continue
        HS = headings(path)
        with open(path, encoding="utf-8", errors="replace") as fh:
            src = fh.read()
        chap = re.search(
            latex_cmd("yoschapter") + r"\s*\{" + re.escape(ch) + r"\}\{(.*?)\}", src
        )
        cur_title = (
            HS.get(int(sec))
            if sec.isdigit() and int(sec) > 0
            else (chap.group(1) if chap else "")
        )
        nxt = None
        if sec.isdigit():
            cands = sorted(k for k in HS if k > int(sec))
            if cands:
                nxt = HS[cands[0]]
        print(f'{key}   file={path}   "{plain(cur_title or "?")[:58]}"')
        if nxt:
            print(f'   next section: "{plain(nxt)[:58]}"')

        start = first_hit(cur_title or "")
        end = first_hit(nxt, start or 0) if nxt else None
        if end is None:
            end = (start + 5) if start is not None else None
        if start is None:
            print("   !! section start not found in original")
            continue
        print(
            "   orig pages: idx %d..%d   (folio %d..%d)"
            % (start, end - 1, start - args.folio_offset, end - 1 - args.folio_offset)
        )

        names = [
            "eq:" + key + "." + n
            for n in re.findall(re.escape("label{eq:" + key + ".") + r"([^}]*)\}", src)
        ]
        ours = [(n.split(".")[-1], A.get(n, ("?", -1))[0]) for n in names]

        rows = extract_margin_tags(od, args.xmin, list(range(start, end)))
        bypage = {}
        for r in rows:
            bypage.setdefault(r["page"], []).append(r["num"])
        ostr = " | ".join(
            "f%d:%s" % (p - 1 - args.folio_offset, ",".join(bypage[p]))
            for p in sorted(bypage)
        )
        print("   OURS n=%-3d %s" % (len(ours), " ".join("%s=%s" % o for o in ours)))
        print("   ORIG n=%-3d %s" % (len(rows), ostr))
        print(
            "   -> OURS %d vs ORIG %d   delta %+d"
            % (len(ours), len(rows), len(ours) - len(rows))
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
