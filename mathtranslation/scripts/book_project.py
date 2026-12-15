"""Shared, standalone book project reader. Paths are relative to the entry directory."""
import argparse
import hashlib
import json
import re
from pathlib import Path

EXCLUDED = {".git", ".review", "backup", "bak", "_bak", "__pycache__", "node_modules"}
SOURCE = {".tex", ".ltx", ".sty", ".cls", ".cfg", ".def", ".bib", ".bst", ".bbx", ".cbx"}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def active(text):
    """Mask literal regions and comments without moving offsets."""
    pattern = r"\\begin\{(verbatim\*?|lstlisting|minted|comment)\}.*?\\end\{\1\}|\\verb\*?([^\w\s]).*?\2|\\[%\\]|%[^\r\n]*"
    return re.sub(pattern, lambda m: m[0] if m[0] == r"\%" else
                  re.sub(r"[^\r\n]", " ", m[0]), text, flags=re.S)


def aux_tree(path):
    root = Path(path).resolve().parent
    seen, chunks = set(), []

    def visit(p):
        p = p.resolve()
        if p in seen:
            return
        seen.add(p)
        data = active(p.read_text("utf-8-sig"))
        chunks.append(data)
        for name in re.findall(r"(?m)^[ \t]*\\@input\s*\{([^{}\r\n]+\.aux)\}", data):
            child = root / name
            visit(child if child.exists() else p.parent / name)

    visit(Path(path))
    return "\n".join(chunks), sorted(seen)


def project(entry, fls=None):
    entry = Path(entry).resolve()
    root = entry.parent
    files, issues, seen, stack = [], [], set(), set()
    events = []
    command = re.compile(r"\\(input|include|subfile|documentclass|LoadClass|usepackage|RequirePackage|addbibresource|bibliography)\b\s*(?:\[[^\]]*\]\s*)?(?:\{([^{}]*)\}|([^\s%{}]+))")
    suffix = dict(documentclass=".cls", LoadClass=".cls", usepackage=".sty",
                  RequirePackage=".sty", addbibresource=".bib", bibliography=".bib")

    def local(p):
        return p.is_relative_to(root) and not EXCLUDED.intersection(
            x.lower() for x in p.relative_to(root).parts)

    def visit(p):
        if p in stack:
            issues.append(f"cycle: {p}")
            return
        if p in seen:
            if p.suffix in (".tex", ".ltx"):
                issues.append(f"repeated input: {p}")
            return
        seen.add(p)
        files.append(p)
        if p.suffix == ".bib":
            return
        stack.add(p)
        text = active(p.read_bytes().decode("utf8"))
        stop = re.search(r"\\(?:endinput\b|end\s*\{document\})", text)
        if stop:
            text = text[:stop.start()]
        pos = 0
        for match in command.finditer(text):
            kind = match[1]
            events.append((p, pos, match.start()))
            pos = match.end()
            for name in (match[2] or match[3]).split(","):
                name = name.strip().strip('"')
                if not name or "\\" in name or "#" in name:
                    if kind not in suffix:
                        issues.append(f"dynamic {kind}: {name} in {p}")
                    continue
                if not Path(name).suffix:
                    name += suffix.get(kind, ".tex")
                child = (root / name).resolve()
                if not child.is_file():
                    child = (p.parent / name).resolve()
                if child.is_file() and local(child):
                    visit(child)
                elif kind not in suffix or kind in ("bibliography", "addbibresource"):
                    issues.append(f"missing or outside scope: {name} in {p}")
        events.append((p, pos, len(text)))
        stack.remove(p)

    visit(entry)
    if any(re.search(r"\\includeonly\s*\{", active(p.read_text("utf8"))) for p in files if p.suffix == ".tex"):
        issues.append("includeonly detected: remove partial-build limits for a book audit")
    mode = "static"
    if fls:
        fls = Path(fls).resolve()
        recorded = set()
        cwd = root
        for line in fls.read_text("utf-8-sig").splitlines():
            if line.startswith("PWD "):
                cwd = Path(line[4:])
            if line.startswith("INPUT "):
                p = (cwd / line[6:].strip('"')).resolve()
                if local(p) and p.suffix.lower() in SOURCE:
                    recorded.add(p)
        if entry not in recorded:
            raise ValueError("recorder does not contain entry")
        for p in recorded:
            if not p.is_file() or p.stat().st_mtime_ns > fls.stat().st_mtime_ns:
                raise ValueError(f"stale recorder input: {p}")
        for p in sorted(recorded - set(files)):
            issues.append(f"recorder-only input: {p}")
        files = [p for p in files if p in recorded or p.suffix == ".bib"] + sorted(recorded - set(files))
        events = [e for e in events if e[0] in files]
        mode = "recorder"
    return files, events, issues, mode


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("entry", type=Path)
    ap.add_argument("--fls")
    ap.add_argument("--aux")
    opts = ap.parse_args()
    paths, _, issues, mode = project(opts.entry, opts.fls)
    aux = aux_tree(opts.aux)[1] if opts.aux else []
    print(json.dumps(dict(mode=mode, issues=issues, inputs={str(p): digest(p) for p in paths},
                          aux=list(map(str, aux))), ensure_ascii=False, indent=2))
    raise SystemExit(bool(issues))
