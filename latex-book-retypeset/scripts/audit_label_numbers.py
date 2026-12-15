#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_label_numbers.py — Verify that numeric suffixes encoded in LaTeX label names
match the actual rendered numbers written into `main.aux`.

Catches omitted statements, unimplemented numbering gaps, and counter drift
(e.g., `thm:3.4` rendering as `3.5`, or `prop:IV.4.20` rendering as `4.19`).

Usage:
    python audit_label_numbers.py [main.aux]
    python audit_label_numbers.py main.aux --roman-as-is

Rules:
- Strips the prefix before `:` (e.g., `thm:3.4` -> `3.4`, `prop:IV.4.20` -> `IV.4.20`)
  before splitting on `.` / `-`.
- By default compares the trailing numeric segments common to both the label body
  and the rendered number (outer parentheses like `(1)` are stripped when comparing).
- With `--roman-as-is`, also compares leading Roman-numeral chapter prefixes
  (e.g., `prop:IV.4.20` vs `IV.4.20`).
- Skips `bib:`, `page:`, `chap:`, and labels whose comparable tail is non-numeric
  (e.g., `exer:R1`).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_project import aux_tree
import argparse
import io
import re

ROMAN_RE = re.compile(r"^[IVXLCDM]+$", re.IGNORECASE)


def brace_balanced(s: str, i: int):
    """Parse one `{...}` group starting at s[i] == '{' with brace balancing.

    Returns (content_without_outer_braces, next_index) or (None, i).
    """
    if i >= len(s) or s[i] != "{":
        return None, i
    depth, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1 : j], j + 1
        j += 1
    return None, j


def parse_newlabels(aux: str):
    """Extract (label_name, rendered_number) pairs from `.aux` text."""
    out = []
    for m in re.finditer(r"\\newlabel\{", aux):
        name, j = brace_balanced(aux, m.end() - 1)
        if name is None:
            continue
        first, _ = brace_balanced(aux, j)
        if first is None:
            continue
        # \newlabel{...}{{number}{page}[...]{anchor}...}
        inner_num, _ = brace_balanced(first, 0)
        rendered = (inner_num if inner_num is not None else first).strip()
        # Unwrap one extra brace pair if present (e.g. `{(1)}`)
        if rendered.startswith("{") and rendered.endswith("}"):
            unwrapped, end_idx = brace_balanced(rendered, 0)
            if unwrapped is not None and end_idx == len(rendered):
                rendered = unwrapped.strip()
        out.append((name, rendered))
    return out


def strip_outer_parens(s: str) -> str:
    s = s.strip()
    if s.startswith("(") and s.endswith(")"):
        return s[1:-1].strip()
    return s


def split_parts(s: str):
    return [p for p in re.split(r"[.\-]", s) if p != ""]


def normalize_part(part: str, roman_as_is: bool):
    if part.isdigit():
        return ("int", int(part))
    if roman_as_is and ROMAN_RE.match(part):
        return ("roman", part.upper())
    return None


def audit_aux_text(aux: str, roman_as_is: bool = False):
    """Return (checked_count, mismatches_list) for the given `.aux` content."""
    labels = parse_newlabels(aux)
    bad = []
    checked = 0
    for name, rendered in labels:
        if name.startswith(("bib:", "page:", "chap:")):
            continue
        r_clean = strip_outer_parens(rendered)
        rparts = split_parts(r_clean)
        if not rparts:
            continue
        r_norm = [normalize_part(p, roman_as_is) for p in rparts]
        if any(x is None for x in r_norm):
            continue

        body = name.split(":", 1)[1] if ":" in name else name
        nparts = split_parts(body)
        if not nparts:
            continue

        k = min(len(nparts), len(rparts))
        n_tail_raw = nparts[-k:]
        r_tail_raw = rparts[-k:]
        n_tail = [normalize_part(p, roman_as_is) for p in n_tail_raw]
        r_tail = r_norm[-k:]
        if any(x is None for x in n_tail):
            continue
        # Ensure we compare compatible token kinds (int vs int, roman vs roman)
        if any(a[0] != b[0] for a, b in zip(n_tail, r_tail)):
            continue

        checked += 1
        if n_tail != r_tail:
            bad.append(
                (
                    name,
                    rendered,
                    ".".join(str(x[1]) for x in n_tail),
                    ".".join(str(x[1]) for x in r_tail),
                )
            )
    return checked, bad


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    elif hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, encoding="utf-8", errors="replace"
        )

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "aux_path",
        nargs="?",
        default="main.aux",
        help="Path to the compiled .aux file (default: main.aux)",
    )
    parser.add_argument(
        "--roman-as-is",
        action="store_true",
        help="Also compare Roman-numeral chapter segments as-is (e.g. IV.4.20)",
    )
    args = parser.parse_args(argv)

    try:
        aux, _ = aux_tree(args.aux_path)
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 1
    checked, bad = audit_aux_text(aux, roman_as_is=args.roman_as_is)
    print(f"labels compared: {checked}, mismatches: {len(bad)}")
    for name, rendered, ntail, rtail in bad:
        print(f'  MISMATCH {name}: rendered "{rendered}" vs name implies "{ntail}"')
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
