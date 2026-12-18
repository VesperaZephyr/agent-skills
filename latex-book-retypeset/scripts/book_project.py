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


def audit_options(root):
    path = Path(root) / "mathtranslation-audit.json"
    if not path.exists():
        path = Path(root) / "book-audit.json"
    opts = json.loads(path.read_text("utf-8-sig")) if path.exists() else {}
    for field in ("inputs", "links"):
        for name, idx in opts.get(field, {}).items():
            if not re.fullmatch("[A-Za-z@]+", name) or type(idx) is not int or not 1 <= idx <= 9:
                raise ValueError(f"{path}: invalid {field} macro or argument number: {name}")
    return opts


def input_calls(text, command, wrappers):
    # Only infer a direct file parameter, never execute TeX or expand paths.
    definition = re.compile(
        r"\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand)\*?\s*"
        r"\{\\([A-Za-z@]+)\}\s*\[([1-9])\]\s*\{\s*"
        r"\\(?:InputIfFileExists|input|include)\s*\{#([1-9])\}")
    defs = list(definition.finditer(text))
    for m in defs:
        if int(m[3]) <= int(m[2]):
            wrappers.setdefault(m[1], int(m[3]))
    # Re-evaluate wrappers after visiting a class at the preceding command.
    token = re.compile(r"\\([a-zA-Z@]+)")
    end = 0
    for m in token.finditer(text):
        if m.start() < end or any(d.start() <= m.start() < d.end() for d in defs):
            continue
        kind = m[1]
        if kind in wrappers:
            pos = m.end()
            for _ in range(wrappers[kind]):
                arg = re.compile(r"\s*\{([^{}]*)\}").match(text, pos)
                if not arg:
                    yield m.start(), m.end(), kind, "#unresolved"
                    break
                pos = arg.end()
            else:
                end = pos
                yield m.start(), pos, kind, arg[1]
        elif (hit := command.match(text, m.start())):
            end = hit.end()
            yield hit.start(), end, kind, hit[2] or hit[3] or ""


def project(entry, fls=None):
    entry = Path(entry).resolve()
    root = entry.parent
    files, issues, seen, stack = [], [], set(), set()
    events = []
    class_files = {}
    options = audit_options(root)
    wrappers = dict(options.get("inputs", {}))
    command = re.compile(r"\\(InputIfFileExists|input|include|subfile|documentclass|LoadClass|usepackage|RequirePackage|addbibresource|bibliography)\b\s*(?:\[[^\]]*\]\s*)?(?:\{([^{}]*)\}|([^\s%{}]+))")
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
        for begin, end, kind, value in input_calls(text, command, wrappers):
            if kind == "documentclass" and value.strip() == "AJbook":
                for key, filename in re.findall(
                        r"(coverpage|fontsetup|titlesetup)\s*=\s*([^,\]]*)", text[begin:end]):
                    if re.fullmatch(r"[-\w./ ]+", filename.strip()):
                        class_files["\\@AJ@"+key] = filename.strip()
            if p.name=="AJbook.cls" and kind=="input" and value in class_files:
                value = class_files[value]
                if value.lower().endswith(".pdf"):
                    continue
            events.append((p, pos, begin))
            pos = end
            # Preserve literal comma filenames and the legacy input-list convention.
            literal = Path(value)
            if not literal.suffix:
                literal = literal.with_suffix(".tex") if literal.name else literal
            split_list = kind in suffix or ("," in value and not any(
                (folder / literal).is_file() for folder in (root, p.parent)))
            for name in (value.split(",") if split_list else [value]):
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
                elif (kind not in suffix and kind != "InputIfFileExists") or kind in ("bibliography", "addbibresource"):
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
    chapters = [p for p in files if p.relative_to(root).parts[0] == "chapters" and p.suffix == ".tex"]
    if not chapters and (root/"chapters").is_dir() and any((root/"chapters").rglob("*.tex")):
        issues.append("zero active files in chapters/: verify wrappers or supply a full recorder")
    for path in options.get("required", []):
        if (root/path).resolve() not in files:
            issues.append(f"required input not active: {path}")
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
