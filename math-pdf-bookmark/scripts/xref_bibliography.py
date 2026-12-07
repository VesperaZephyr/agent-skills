"""Index numbered bibliography entries and find bracketed citations in PDF text."""

import re
import unicodedata
from collections import defaultdict

import pymupdf as fitz

HEADING = re.compile(r"^(?:参考文献|引用文献|References|Bibliography)$", re.I)
ENTRY = re.compile(r"^\s*\[(\d{1,4})\]")
CITATION = re.compile(r"\[(\d{1,4}(?:[,，、;；–—−-]\d{1,4})*)\]")
CUE = re.compile(r"参考|参见|详见|文献|见|cites?|see|references?|cf\.", re.I)


def normalize(text):
    return unicodedata.normalize("NFKC", text)


def bibliography_from_outline(doc):
    outline = doc.get_toc()
    choices = []
    for i, (level, title, page) in enumerate(outline):
        if not HEADING.fullmatch(normalize(title).strip().replace(" ", "")):
            continue
        end = next((p - 1 for l, _, p in outline[i + 1:] if l <= level), len(doc))
        if end > page - 1:
            choices.append((page - 1, end))
    return choices[0] if len(choices) == 1 else None


def bibliography_candidates(doc, excluded, reviewed=None):
    """Return link records for a unique numbered bibliography.

    Reviewed maps supply zero-based page indexes and top-origin y coordinates.
    They can also identify the bibliography's physical start when no outline exists.
    """
    bounds = bibliography_from_outline(doc)
    if reviewed:
        targets = {}
        for key, value in reviewed.items():
            number, (page, y) = int(key), value
            if not (number > 0 and 0 <= page < len(doc) and 0 <= y < doc[page].rect.height):
                raise ValueError(f"Invalid reviewed bibliography entry {key}")
            targets[number] = (page, y)
        start = min(page for page, y in targets.values())
    elif bounds:
        start, end = bounds
        occurrences = defaultdict(list)
        for page in range(start, end):
            for block in doc[page].get_text("dict", flags=fitz.TEXTFLAGS_TEXT)["blocks"]:
                for line in block["lines"]:
                    value = normalize("".join(span["text"] for span in line["spans"]))
                    match = ENTRY.match(value)
                    if match:
                        occurrences[int(match[1])].append((page, line["bbox"][1]))
        targets = {number: positions[0] for number, positions in occurrences.items()
                   if number > 0 and len(positions) == 1}
        # A monotone bibliography beginning with [1] distinguishes it from prose lists.
        if not targets or 1 not in targets or len(targets) < 3:
            return []
        sorted_positions = [targets[k] for k in sorted(targets)]
        if sorted_positions != sorted(sorted_positions):
            return []
    else:
        return []

    for i in range(start):
        if i in excluded:
            continue
        page = doc[i]
        for block in page.get_text("rawdict", flags=fitz.TEXTFLAGS_TEXT)["blocks"]:
            for line in block["lines"]:
                chars = [
                    (char, ch["bbox"])
                    for span in line["spans"]
                    for ch in span["chars"]
                    for char in normalize(ch["c"])
                    if not char.isspace()
                ]
                s = "".join(char for char, _ in chars)
                for m in CITATION.finditer(s):
                    number_spans = list(re.finditer(r"\d+", m[1]))
                    ids = [int(n[0]) for n in number_spans]
                    ahead = s[max(0, m.start()-18):m.start()]
                    if any(n not in targets for n in ids):
                        continue
                    # Grouped brackets also look like intervals or index lists.
                    if len(ids) > 1 and not CUE.search(ahead):
                        continue
                    if re.search(r"[∈∉=<>⊂⊆∪∩]$", ahead) or re.match(r"[=+−∪∩]", s[m.end():]):
                        continue
                    if re.search(r"(?:^|[^A-Za-z])[A-Za-z0-9]$", ahead) and m.start():
                        gap = chars[m.start()][1][0] - chars[m.start()-1][1][2]
                        if gap < 1 and not CUE.search(ahead):
                            continue
                    if any(a >= b for a, b in zip(ids, ids[1:])) and re.search(r"[–—−-]", m[1]):
                        continue
                    for n, piece in zip(ids, number_spans):
                        a, b = m.span() if len(ids) == 1 else (
                            m.start(1) + piece.start(), m.start(1) + piece.end())
                        rect = fitz.Rect(chars[a][1])
                        for _, box in chars[a+1:b]:
                            rect |= fitz.Rect(box)
                        if rect.width > 64 or rect.height > 30 or rect not in page.rect:
                            continue
                        target, y = targets[n]
                        yield {
                            "page0": i, "page": i + 1, "rect": list(rect),
                            "kind": "bibliography", "num": n, "text": s[a:b],
                            "target_page": target + 1, "target_y": y, "target_text": f"[{n}]",
                            "how": "reviewed-bibliography" if reviewed else "numbered-bibliography",
                        }
