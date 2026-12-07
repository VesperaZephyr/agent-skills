#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Full-width -> half-width punctuation normalizer (dedicated post-merge pass).

Features:
- Two explicit modes: `--report` (stats only) and `--apply` (in-place write with
  optional `--backup-dir`); default with neither flag is dry-run.
- Skips verbatim/lstlisting/Verbatim/minted environments and unescaped `%`
  comments (properly handling `\\%` line breaks before comments) unless
  `--punctuate-comments` is passed.
- Maps Chinese curly double quotes to TeX ligatures (`` `` `` and `''`), and
  single quotes to `` ` `` and `'`; overridable via `--map k=v` or `--no-map k`.
- Preserves original line endings (CRLF/LF) and single UTF-8 BOM (never
  duplicates BOM bytes).

Usage:
  python unify_punct_halfwidth.py chapters/*.tex --report
  python unify_punct_halfwidth.py chapters/ch16.tex --apply --backup-dir work/bak
  python unify_punct_halfwidth.py ch.tex --apply --map '、=,'
"""
import argparse
import io
import os
import re
import shutil
import sys

DEFAULT_MAP = {
    "，": ",",
    "。": ".",
    "：": ":",
    "；": ";",
    "？": "?",
    "！": "!",
    "（": "(",
    "）": ")",
    "、": ",",
    "“": "``",
    "”": "''",
    "‘": "`",
    "’": "'",
    "「": "``",
    "」": "''",
    "『": "``",
    "』": "''",
}
SKIP_ENVS = ("verbatim", "verbatim*", "lstlisting", "Verbatim", "minted")


def find_comment_start(line: str) -> int:
    """Return index of first unescaped `%` in line, or -1 if none."""
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "%":
            return i
        i += 1
    return -1


def protected_spans(lines, punctuate_comments: bool):
    """Return dict: line_index -> set of protected character indices."""
    prot = {}
    env_names = "|".join(re.escape(e) for e in SKIP_ENVS)
    env_re = re.compile(r"\\(begin|end)\{(" + env_names + r")\}")
    in_env = None
    for i, line in enumerate(lines):
        s = set()
        if in_env is not None:
            end_pat = r"\end{" + in_env + "}"
            idx = line.find(end_pat)
            if idx >= 0:
                s.update(range(0, idx + len(end_pat)))
                in_env = None
            else:
                s.update(range(len(line)))
        else:
            m = env_re.search(line)
            if m and m.group(1) == "begin":
                in_env = m.group(2)
                s.update(range(m.start(), len(line)))
        if not punctuate_comments:
            cm_idx = find_comment_start(line)
            if cm_idx >= 0:
                s.update(range(cm_idx, len(line)))
        if s:
            prot[i] = s
    return prot


def transform_text(raw_text: str, mapping: dict, punctuate_comments: bool):
    """Transform text (without leading BOM) and return (new_text, counts, lines_changed)."""
    lines = raw_text.split("\n")
    prot = protected_spans(lines, punctuate_comments)
    counts = {}
    changed = 0
    out = []
    for i, line in enumerate(lines):
        skip = prot.get(i, set())
        buf = []
        hit = False
        for j, ch in enumerate(line):
            if j in skip or ch not in mapping:
                buf.append(ch)
                continue
            counts[ch] = counts.get(ch, 0) + 1
            buf.append(mapping[ch])
            hit = True
        if hit:
            changed += 1
        out.append("".join(buf))
    return "\n".join(out), counts, changed


def main(argv=None):
    ap = argparse.ArgumentParser(description="fullwidth -> halfwidth punctuation")
    ap.add_argument("files", nargs="+")
    ap.add_argument(
        "--map",
        action="append",
        default=[],
        help="extra or override mapping k=v (value may be multi-character, e.g. ``)",
    )
    ap.add_argument(
        "--no-map",
        action="append",
        default=[],
        help="exclude a default mapping key",
    )
    ap.add_argument("--punctuate-comments", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backup-dir", help="copy originals here before apply")
    a = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mapping = dict(DEFAULT_MAP)
    for kv in a.map:
        k, v = kv.split("=", 1)
        mapping[k] = v
    for k in a.no_map:
        mapping.pop(k, None)

    grand = {}
    for f in a.files:
        with open(f, "rb") as in_fh:
            raw_bytes = in_fh.read()
        had_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
        raw_text = raw_bytes.decode("utf-8-sig")
        new_text, counts, changed = transform_text(
            raw_text, mapping, a.punctuate_comments
        )
        for k, v in sorted(counts.items()):
            grand[k] = grand.get(k, 0) + v
        status = "REPORT" if a.report else ("APPLIED" if a.apply else "DRY")
        print(
            f"{status}  {f}: lines_changed={changed} "
            f"chars={sum(counts.values())} {counts}"
        )
        if a.apply and changed:
            if a.backup_dir:
                os.makedirs(a.backup_dir, exist_ok=True)
                dst = os.path.join(a.backup_dir, os.path.basename(f) + ".bak-punct")
                shutil.copy2(f, dst)
            enc = "utf-8-sig" if had_bom else "utf-8"
            with io.open(f, "w", encoding=enc, newline="") as out_fh:
                out_fh.write(new_text)

    print("\nTotal:")
    for k, v in sorted(grand.items(), key=lambda x: -x[1]):
        print(f"  {k!r} -> {mapping[k]!r} : {v}")
    if not (a.report or a.apply):
        print("\n(dry-run, no files modified; pass --report for stats or --apply to write)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
