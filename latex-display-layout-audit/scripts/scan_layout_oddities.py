#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan chapters/*.tex for display-math layout oddities (comment-safe).

Usage:
    python scan_layout_oddities.py [chapters_dir]
    (default: ./chapters relative to cwd)

Reports:
 (A) display env nested inside another display env  <-- reliable "fake alignment" detector
 (B) numbered env (align/gather/multline/...) where EVERY top-level row is \\notag
     <-- usually legitimate unnumbered multi-line derivations; spot-check only
 (C) stacked consecutive single-line displays (\\[...\\], $$...$$, equation/gtmeq)
     separated only by whitespace/comments
"""
import argparse
import re
import sys
from pathlib import Path

ENVS = [
    "align",
    "align*",
    "aligned",
    "alignat",
    "alignat*",
    "gather",
    "gather*",
    "gathered",
    "multline",
    "multline*",
    "eqnarray",
    "eqnarray*",
    "split",
    "yoslines",
    "flalign",
    "flalign*",
    "displaylines",
    "equation",
    "equation*",
]
NUMBERED = {"align", "gather", "multline", "flalign", "alignat", "eqnarray"}
ENV_PATTERN = "|".join(map(re.escape, ENVS))
BEGIN_RE = re.compile(r"\\begin\{(" + ENV_PATTERN + r")\}")
END_RE = re.compile(r"\\end\{(" + ENV_PATTERN + r")\}")
OPAQUE_RE = re.compile(
    r"\\begin\{(verbatim\*?|Verbatim|lstlisting|minted|comment)\}.*?\\end\{\1\}"
    r"|\\verb\*?([^\w\s]).*?\2",
    re.S,
)
STACK_BLOCK_RE = re.compile(
    r"\\\[.*?\\\]|\$\$.*?\$\$|\\begin\{(equation\*?|gtm[\w]*eq[\w]*\*?)\}.*?\\end\{\1\}",
    re.S,
)


def strip_comments(text: str, mask_opaque_token: str = " ") -> str:
    """Mask verbatim/comment envs and `%` comment bodies while preserving line numbers."""
    text = OPAQUE_RE.sub(
        lambda m: re.sub(r"[^\r\n]", mask_opaque_token, m.group(0)), text
    )
    out = []
    for line in text.splitlines(keepends=True):
        i = 0
        n = len(line)
        cut = n
        while i < n:
            if line[i] == "\\":
                i += 2
                continue
            if line[i] == "%":
                cut = i
                break
            i += 1
        ending = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
        body = line[:cut]
        if cut < n and ending and not body.endswith(ending):
            body += ending
        out.append(body)
    return "".join(out)


def scan_file(path: Path):
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    src = strip_comments(raw)
    toks = sorted(
        [(m.start(), m.group(1), "begin") for m in BEGIN_RE.finditer(src)]
        + [(m.start(), m.group(1), "end") for m in END_RE.finditer(src)],
        key=lambda t: t[0],
    )
    stack, records = [], []
    for pos, name, kind in toks:
        if kind == "begin":
            stack.append((name, pos))
        else:
            if not stack:
                continue
            nm, bp = stack.pop()
            if nm != name:
                continue
            bs = bp + len(f"\\begin{{{nm}}}")
            records.append(
                dict(
                    env=nm,
                    begin=bp,
                    body_start=bs,
                    body_end=pos,
                    outer=[s[0] for s in stack],
                )
            )
    return src, records


def top_level_rows(body: str):
    rows, depth, env_depth, cur, i = [], 0, 0, [], 0
    n = len(body)
    while i < n:
        if body.startswith("\\begin{", i):
            env_depth += 1
        elif body.startswith("\\end{", i):
            env_depth = max(0, env_depth - 1)
        c = body[i]
        if c == "\\" and i + 1 < n:
            if body[i + 1] == "\\" and depth == 0 and env_depth == 0:
                rows.append("".join(cur))
                cur = []
                i += 2
                continue
            cur.append(body[i : i + 2])
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth = max(0, depth - 1)
        cur.append(c)
        i += 1
    rows.append("".join(cur))
    return rows


def scan_dir(chapters_dir: Path):
    nested, unnumbered = [], []
    for path in sorted(chapters_dir.rglob("*.tex")):
        base = path.relative_to(chapters_dir).as_posix()
        src, recs = scan_file(path)

        def lineno(p):
            return src.count("\n", 0, p) + 1

        for r in recs:
            if r["outer"] and r["outer"][-1] not in {"equation", "equation*"}:
                nested.append((base, lineno(r["begin"]), r["env"], r["outer"][-1]))
            if r["env"] in NUMBERED:
                body = src[r["body_start"] : r["body_end"]]
                rows = [x for x in top_level_rows(body) if x.strip()]
                if len(rows) >= 2 and all(
                    "\\notag" in x or "\\nonumber" in x for x in rows
                ):
                    unnumbered.append((base, lineno(r["begin"]), r["env"], len(rows)))
    return nested, unnumbered


def scan_stacked(chapters_dir: Path):
    stacked = []
    for path in sorted(chapters_dir.rglob("*.tex")):
        base = path.relative_to(chapters_dir).as_posix()
        raw = path.read_text(encoding="utf-8-sig", errors="replace")
        # Keep opaque (verbatim/comment) blocks non-blank so displays across them do not merge.
        src = strip_comments(raw, mask_opaque_token="\x00")
        groups = []
        for m in STACK_BLOCK_RE.finditer(src):
            if groups and not src[groups[-1][-1].end() : m.start()].strip():
                groups[-1].append(m)
            else:
                groups.append([m])
        for g in groups:
            if len(g) >= 2:
                stacked.append((base, src.count("\n", 0, g[0].start()) + 1, len(g)))
    return stacked


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "chapters",
        nargs="?",
        default="chapters",
        help="Directory containing .tex files (default: chapters)",
    )
    args = parser.parse_args(argv)
    chapters_dir = Path(args.chapters)
    if not chapters_dir.is_dir():
        parser.error(f"not a directory: {chapters_dir}")

    nested, unnumbered = scan_dir(chapters_dir)
    stacked = scan_stacked(chapters_dir)
    print(f"=== (A) NESTED display envs ({len(nested)}) ===")
    for b, l, e, o in nested:
        print(f"  {b:<16s} L{l:<6d} {e:<12s}  inside  {o}")
    print()
    print(f"=== (B) numbered env with ALL rows \\notag ({len(unnumbered)})  [spot-check only] ===")
    for b, l, e, n in unnumbered:
        print(f"  {b:<16s} L{l:<6d} {e:<12s}  rows={n}")
    print()
    print(f"=== (C) STACKED single-line displays ({len(stacked)}) ===")
    for b, l, n in stacked:
        print(f"  {b:<16s} L{l:<6d} blocks={n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
