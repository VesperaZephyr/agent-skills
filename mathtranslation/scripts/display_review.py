"""Template-independent display candidates and recorder-based review ledger."""
import argparse
import csv
import hashlib
import re
from pathlib import Path

from book_project import project

BLOCK = re.compile(
    r"\\\[(.*?)\\\]|\$\$(.*?)\$\$|\\begin\s*\{((?:equation|align|alignat|flalign|gather|multline|eqnarray|displaylines|yoslines|gtm[\w]*eq[\w]*)\*?)\}"
    r"(.*?)\\end\s*\{\3\}", re.S)
MASK = re.compile(r"\\begin\{(verbatim\*?|lstlisting|minted|comment)\}.*?\\end\{\1\}"
                  r"|\\verb\*?([^\w\s]).*?\2|\\[%\\]|%[^\r\n]*", re.S)
REL = re.compile(r"(?:[=<>]|\\(?:leq?|geq?|iff|cong|simeq|equiv|sim|approx|subset(?:eq)?|supset(?:eq)?|implies)\b)")
INNER_NON_DISPLAY = re.compile(
    r"\\begin\{(pmatrix|bmatrix|Bmatrix|vmatrix|Vmatrix|matrix|smallmatrix|cases|dcases|array|subarray|CD|tikzcd)\}.*?\\end\{\1\}",
    re.S)
FIELDS = "file lines kind digest pdf_sha256 source_page pdf_page layout relation_column notes_column visual status reason".split()


def outer_row(row):
    """Hide subscripts, macro arguments and escaped ampersands."""
    row = re.sub(r"\\\\|\\[{}&]", lambda m: m[0] if m[0] == r"\\" else " ", row)
    while True:
        reduced = re.sub(r"\{[^{}]*\}", " ", row)
        if row == reduced:
            return row
        row = reduced


def scan(text):
    def mask(m):
        if m[0] in (r"\%", r"\\"):
            return m[0]
        return re.sub(r"[^\r\n]", " ", m[0])

    code = MASK.sub(mask, text)
    groups = []
    for block in BLOCK.finditer(code):
        if groups and not code[groups[-1][-1].end():block.start()].strip():
            groups[-1].append(block)
        else:
            groups.append([block])
    for group in groups:
        flags = []
        if len(group) > 1:
            flags.append(f"consecutive display-math ({len(group)-1} boundaries)")
        for block in group:
            body = (block[1] if block[1] is not None else (block[2] if block[2] is not None else block[4])).strip()
            env_name = block[3] or ""
            if REL.match(body):
                flags.append("leading relation")
            if re.fullmatch(r"(?:&|\s|\\parallel)+", body) and r"\parallel" in body:
                flags.append("isolated parallel")
            inner = re.fullmatch(r"\\begin\{(aligned|split)\}(?:\[[^\]]*\])?(.*?)\\end\{\1\}\s*[.,;:]?", body, re.S)
            if inner:
                body = inner[2]
            if inner or env_name in ("align", "align*", "alignat", "alignat*", "flalign", "flalign*"):
                # Replace harmless inner matrices/cases/arrays so outer alignment is still audited.
                cleaned = INNER_NON_DISPLAY.sub(" MATRIX ", body)
                if r"\begin" in cleaned:
                    continue
                # Drop braced substack and annotation contents before splitting rows.
                cleaned = outer_row(cleaned)
                rows = [r.strip() for r in re.split(r"\\\\(?:\[[^\]]*\])?", cleaned) if r.strip()]
                if len(rows) > 1:
                    relations = [r for r in rows if REL.search(r)]
                    if len(relations) >= 2 and any("&" not in r for r in relations):
                        flags.append("missing alignment tab")
                    # Compare leading relation positions. A uniform hanging chain is
                    # valid. Keep reviewing indented new equations and mixed columns.
                    indents = set()
                    for row in rows:
                        start = re.match(r"&\s*((?:\\q?quad\b\s*)*)",row)
                        if not start:
                            continue
                        rest = row[start.end():]
                        if REL.match(rest):
                            indents.add(re.sub(r"\s+", "", start[1]))
                        elif REL.search(rest) and not re.match(r"\s*\(",rest) and (re.match(r"\\hspace\b",rest) or (start[1]
                                and not re.match(r"(?:[+-]|\\(?:times|cdot|cup|cap)\b)",rest))):
                            flags.append("possible fake alignment")
                        if re.fullmatch(r"\\(?:i*int|sum|prod)(?:\s*[_^]\s*(?:\\[a-zA-Z]+|\w)?)*\s*",rest):
                            flags.append("isolated large operator")
                    if len(indents)>1 or (any(indents) and any(
                            re.match(r"[^&]+&\s*",r) and REL.match(r.split("&",1)[1].lstrip())
                            for r in rows)):
                        flags.append("inconsistent relation indentation")
                    if any(re.fullmatch(r"[\s&]*\\parallel[\s&]*", r) for r in rows):
                        flags.append("isolated parallel")
        start, end = group[0].start(), group[-1].end()
        if flags or r"\\" in code[start:end]:
            first = code.count("\n", 0, start) + 1
            last = first + code.count("\n", start, end)
            digest = hashlib.sha256(text[start:end].encode()).hexdigest()
            yield first, last, list(dict.fromkeys(flags)), digest


def inventory(entry, fls):
    paths, _, issues, _ = project(entry, fls)
    if issues:
        raise ValueError("\n".join(issues))
    for path in paths:
        if path.suffix not in (".tex", ".ltx"):
            continue
        for a, b, flags, digest in scan(path.read_text("utf-8-sig")):
            yield [path.relative_to(entry.resolve().parent).as_posix(), f"{a}-{b}",
                   ", ".join(flags) or "multiline", digest]


def verify(expected, rows):
    if [r[:5] for r in rows] != expected:
        raise ValueError("stale, missing or duplicate display rows")
    for i, row in enumerate(rows, 2):
        if (len(row) != len(FIELDS) or not all(v.strip() for v in row[:-1])
                or row[-3] != "checked" or row[-2] not in ("verified", "exception")
                or (row[-2] == "exception" and not row[-1].strip())):
            raise ValueError(f"incomplete review at ledger line {i}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("entry", type=Path)
    ap.add_argument("--fls", required=True, type=Path)
    ap.add_argument("ledger", type=Path)
    ap.add_argument("--pdf", required=True, type=Path)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    try:
        pdf_hash = hashlib.sha256(args.pdf.read_bytes()).hexdigest()
        expected = [r + [pdf_hash] for r in inventory(args.entry, args.fls)]
        with args.ledger.open("r" if args.check else "x", encoding="utf-8-sig", newline="") as f:
            if args.check:
                reader = csv.reader(f, delimiter="\t")
                if next(reader, []) != FIELDS:
                    raise ValueError("wrong ledger header")
                verify(expected, list(reader))
            else:
                writer = csv.writer(f, delimiter="\t")
                writer.writerow(FIELDS)
                for row in expected:
                    writer.writerow(row + [""] * (len(FIELDS)-5))
        print(f"{len(expected)} display groups")
    except (OSError, ValueError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
