#!/usr/bin/env python3
r"""List single-letter upright wrappers in TeX sources for manual font review.

OCR frequently turns an ordinary math variable into \mathrm{X}, \text{X},
\mathbf{X} or a text-mode box. This script only produces a review list: it
does not rewrite sources and it does not decide whether a wrapper is correct.
Semantic alphabets (\mathbb, \mathcal, \mathfrak) and multi-letter named
operators are not reported as defects. Verified exceptions can be kept in an
allowlist (one TSV row per item) so later runs stay quiet.
"""

import argparse
import pathlib
import re
import sys

WRAPPERS = (
    "mathrm", "textnormal", "textrm", "text", "mbox", "hbox",
    "mathsf", "mathtt", "mathbf", "operatorname",
)
PROTECTED = ("mathbb", "mathcal", "mathscr", "mathfrak", "mathbfit")
SKIP_DIRS = {"build", "bak", "backup", "work", "render", "_scratch", ".git"}
SINGLE = re.compile(r"^(?:[A-Za-z]|\\[A-Za-z@]+)$")


def iter_tex(roots):
    seen = set()
    for raw in roots:
        path = pathlib.Path(raw)
        files = [path] if path.is_file() else sorted(path.rglob("*.tex"))
        for file in files:
            if any(part in SKIP_DIRS for part in file.parts):
                continue
            key = file.resolve()
            if key not in seen:
                seen.add(key)
                yield file


def uncomment(line):
    out = []
    for char in line:
        if char == "%" and (not out or out[-1] != "\\"):
            break
        out.append(char)
    return "".join(out)


def read_group(text, start):
    """Return (content, end_index) for the balanced {...} starting at start."""
    if start >= len(text) or text[start] != "{":
        return None
    depth = 0
    i = start
    while i < len(text):
        char = text[i]
        if char == "\\":
            i += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i + 1
        i += 1
    return None


def source_lines(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    in_verbatim = False
    for number, raw in enumerate(text.splitlines(), 1):
        if re.search(r"\\begin\{verbatim\*?\}", raw):
            in_verbatim = True
            continue
        if in_verbatim:
            if re.search(r"\\end\{verbatim\*?\}", raw):
                in_verbatim = False
            continue
        yield number, uncomment(raw).rstrip("\r")


def find_wrappers(line, names):
    for name in names:
        for match in re.finditer(r"\\" + name + r"\s*\{", line):
            group = read_group(line, match.end() - 1)
            if group is not None:
                yield name, match.start(), group[0]


def parse_allowlist(files):
    allowed = set()
    for raw in files:
        path = pathlib.Path(raw)
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in re.split(r"\t|\s{2,}", line)]
            if len(parts) < 3:
                raise ValueError(f"{raw}: expected 'file  line  configuration': {line}")
            allowed.add((pathlib.PurePosixPath(parts[0]).as_posix(), parts[1], parts[2]))
    return allowed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", help="TeX files or directories")
    parser.add_argument("--allow", action="append", default=[], help="TSV allowlist of verified exceptions")
    parser.add_argument("--show-protected", action="store_true", help="also list semantic alphabets")
    parser.add_argument("--context", type=int, default=150, help="context characters (default 150)")
    parser.add_argument("--out", help="write TSV here instead of stdout")
    parser.add_argument("--strict", action="store_true", help="exit 1 when unreviewed candidates remain")
    args = parser.parse_args()

    allowed = parse_allowlist(args.allow)
    rows = []
    for path in iter_tex(args.roots):
        rel = path.as_posix()
        for number, line in source_lines(path):
            for name, _, content in find_wrappers(line, WRAPPERS):
                candidate = content.strip()
                if not SINGLE.match(candidate):
                    continue
                configuration = "\\" + name + "{" + candidate + "}"
                key = (rel, str(number), configuration)
                # Also accept allowlist rows keyed by basename.
                basename_key = (path.name, str(number), configuration)
                classification = "ALLOW" if key in allowed or basename_key in allowed else "REVIEW"
                rows.append((rel, number, configuration, classification, line.strip()[:args.context]))
            if args.show_protected:
                for name, _, content in find_wrappers(line, PROTECTED):
                    configuration = "\\" + name + "{" + content.strip() + "}"
                    rows.append((rel, number, configuration, "PROTECTED", line.strip()[:args.context]))

    rows.sort(key=lambda row: (row[0], row[1], row[2]))
    header = "file\tline\tconfiguration\tclassification\tcontext"
    lines = [header] + ["\t".join(str(cell) for cell in row) for row in rows]
    output = "\n".join(lines) + "\n"
    if args.out:
        pathlib.Path(args.out).write_text(output, encoding="utf-8", newline="\n")
        print(f"{len(rows)} row(s) written to {args.out}")
    else:
        try:
            sys.stdout.write(output)
        except BrokenPipeError:
            return 0

    if args.strict and any(row[3] == "REVIEW" for row in rows):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
