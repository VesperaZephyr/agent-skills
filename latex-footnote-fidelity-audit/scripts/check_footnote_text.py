#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prove that every footnote the OCR recorded reached the delivered .tex.

Usage:
    python check_footnote_text.py <project-root> [chapter numbers...]

`<project-root>` must hold `src/chN.blocks.md` (OCR dump) and
`chapters/ch0N.tex` (delivered book). Default chapter range is 1..7.
Exit status is non-zero when a note is unaccounted for.
"""
import argparse
import os
import re
import sys

BLOCK = re.compile(
    r"^<<p(\d+)\|([a-z_]+)\|bbox=\[([^\]]*)\]>>(.*?)(?=^<<p|\Z)", re.S | re.M
)
HEAD = re.compile(r"^\s*\$\s*\^\{?(\d+)\}?\s*\$\s*(\S.*)$", re.S)


def norm(s: str) -> str:
    s = re.sub(r"\\index\{[^{}]*\}", "", s)
    s = re.sub(r"\$[^$]*\$", " ", s)
    s = re.sub(r"\\[a-zA-Z]+", " ", s)
    s = re.sub(r"[^A-Za-z]+", " ", s)
    return " ".join(s.split()).lower()


def ocr_notes(root: str, ch: int):
    """Return ({number: (page, body)}, duplicate_numbers) -- first occurrence wins."""
    path = os.path.join(root, "src", f"ch{ch}.blocks.md")
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    seen, dup = {}, []
    for m in BLOCK.finditer(text):
        if m.group(2) not in ("footnote", "text"):
            continue
        h = HEAD.match(m.group(4))
        if not h:
            continue
        n = int(h.group(1))
        if n in seen:
            dup.append(n)
        else:
            seen[n] = (m.group(1), h.group(2))
    return seen, dup


def check_chapters(root: str, chapters):
    bad = 0
    for ch in chapters:
        tex_path = os.path.join(root, "chapters", f"ch{ch:02d}.tex")
        with open(tex_path, encoding="utf-8", errors="replace") as fh:
            tex = fh.read()
        n_tex = len(re.findall(r"\\footnote\{", tex))
        notes, dup = ocr_notes(root, ch)
        flat = norm(tex)

        missing = []
        for num in sorted(notes):
            words = norm(notes[num][1]).split()
            if not words:
                continue
            n = min(3, len(words))
            if not any(
                " ".join(words[i : i + n]) in flat
                for i in range(max(1, len(words) - n + 1))
            ):
                missing.append(num)

        status = "OK" if not missing else "CHECK"
        print(
            "ch%02d  OCR notes %2d  \\footnote{} in .tex %2d  %-5s  unmatched %s"
            % (ch, len(notes), n_tex, status, missing or "-")
        )
        if dup:
            print(
                "        NOTE: OCR repeats number(s) %s -- the first one wins; "
                "check the original page" % sorted(set(dup))
            )
        for num in missing:
            print(
                "        note %d (OCR p%s): %s"
                % (num, notes[num][0], re.sub(r"\s+", " ", notes[num][1])[:90])
            )
            bad = 1
        if n_tex < len(notes) - len(missing):
            print("        .tex has fewer notes than the OCR dump -- real loss")
            bad = 1
    return bad


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="Project root containing src/chN.blocks.md and chapters/ch0N.tex",
    )
    parser.add_argument(
        "chapters",
        nargs="*",
        type=int,
        help="Chapter numbers to check (default: 1..7)",
    )
    args = parser.parse_args(argv)
    chapters = args.chapters or list(range(1, 8))
    bad = check_chapters(args.root, chapters)
    print()
    print("footnote text check: %s" % ("FAIL" if bad else "OK"))
    return bad


if __name__ == "__main__":
    sys.exit(main())
