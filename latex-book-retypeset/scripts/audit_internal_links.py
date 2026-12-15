#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit every internal link target in a LaTeX project against `main.aux`.

Checks `\\ref`, `\\ref*`, `\\eqref`, `\\pageref`, `\\pageref*`, `\\autoref`,
`\\autoref*`, `\\cref`, `\\Cref`, and `\\hyperref[...]` against the labels
written to the main AUX or its included AUX files. Strips unescaped `%` comments, ignores macro
parameters (`#1`), supports comma-separated multi-key `\\cref{a,b}`, and uses
brace-balanced `\\newlabel` parsing.

Usage:
    python audit_internal_links.py [--aux main.aux] [--root .] [--quiet]

Exit code 0 when every target resolves, 1 otherwise.
"""
from pathlib import Path
import argparse
import os
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_project import active, aux_tree, project

BS = chr(92)
REF_RE = re.compile(
    r"\\(?P<cmd>ref\*?|eqref|pageref\*?|autoref\*?|cref|Cref)\{(?P<brace>[^}\n]*)\}"
    r"|\\(?P<hcmd>hyperref)\[(?P<bracket>[^\]\n]*)\]"
)


def strip_comments(text: str) -> str:
    """Strip unescaped `%` comments while preserving exact line count."""
    out_lines = []
    for line in text.splitlines(keepends=True):
        i = 0
        n = len(line)
        cut = n
        while i < n:
            ch = line[i]
            if ch == "\\":
                i += 2
                continue
            if ch == "%":
                cut = i
                break
            i += 1
        # Keep trailing newline(s) intact
        ending = ""
        if line.endswith("\r\n"):
            ending = "\r\n"
        elif line.endswith("\n"):
            ending = "\n"
        body = line[:cut]
        if cut < n and ending and not body.endswith(ending):
            body += ending
        out_lines.append(body)
    return "".join(out_lines)


def balanced(s: str, pos: int):
    """s[pos] == '{' -> (content, index just past closing brace) or (None, pos)."""
    if pos >= len(s) or s[pos] != "{":
        return None, pos
    depth = 0
    i = pos
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return s[pos + 1 : i], i + 1
        i += 1
    return None, n


def read_labels(aux_path: str) -> dict:
    aux, _ = aux_tree(aux_path)
    labels = {}
    i = 0
    needle = BS + "newlabel"
    while True:
        j = aux.find(needle, i)
        if j < 0:
            break
        key, k = balanced(aux, j + len(needle))
        if key is None:
            i = j + len(needle)
            continue
        val, k = balanced(aux, k)
        if val is None:
            i = k
            continue
        labels[key] = val
        i = k
    return labels


def iter_tex(root: str):
    skip = {
        "work",
        "bak",
        "_bak",
        "backup",
        "render",
        "build",
        "out",
        ".git",
        "node_modules",
    }
    seen = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip and not (
            Path(dirpath).name.lower() == ".review" and d.lower() == "frozen"
        )]
        for name in filenames:
            if not name.endswith(".tex"):
                continue
            ap = os.path.abspath(os.path.join(dirpath, name))
            if ap in seen:
                continue
            seen.add(ap)
            yield ap


def audit_project(aux_path: str, root: str, entry=None, fls=None):
    labels = read_labels(aux_path)
    problems = []
    total = 0
    if entry:
        paths, _, issues, _ = project(Path(root) / entry, fls)
        if issues:
            raise ValueError("; ".join(issues))
        sources = [p for p in paths if p.suffix in {".tex", ".ltx"}]
    else:
        sources = sorted(iter_tex(root))
    for f in sources:
        with open(f, encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
        txt = active(raw) if entry else strip_comments(raw)
        for m in REF_RE.finditer(txt):
            if m.group("cmd"):
                kind = m.group("cmd")
                raw_val = m.group("brace").strip()
                keys = (
                    [k.strip() for k in raw_val.split(",") if k.strip()]
                    if kind in ("cref", "Cref")
                    else [raw_val]
                )
            else:
                kind = m.group("hcmd")
                keys = [m.group("bracket").strip()]
            ln = txt[: m.start()].count("\n") + 1
            for key in keys:
                if not key or "#" in key:
                    continue
                total += 1
                if key not in labels:
                    problems.append((os.path.relpath(f, root), ln, kind, key))
    return labels, total, problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--aux", default="main.aux")
    ap.add_argument("--root", default=".")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--entry")
    ap.add_argument("--fls")
    a = ap.parse_args(argv)

    if a.fls and not a.entry:
        ap.error("--fls requires --entry")
    if not os.path.exists(a.aux):
        print(f"aux not found: {a.aux} (compile first)", file=sys.stderr)
        return 1
    try:
        labels, total, problems = audit_project(a.aux, a.root, a.entry, a.fls)
    except (OSError, ValueError) as exc:
        print(f"Cannot read audit input: {exc}", file=sys.stderr)
        return 1

    if not a.quiet:
        print(f"labels: {len(labels)}")
        print(f"links checked: {total}")
    print(f"missing targets: {len(problems)}")
    for x in problems:
        print("  %s:%d  %s  [%s]" % x)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
