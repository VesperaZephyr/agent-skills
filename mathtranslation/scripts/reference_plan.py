"""Plan exact, scope-aware links. Apply only reviewed rows from an unchanged project."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import shutil
import tempfile
import uuid

from audit_bare_references import mask_tex, group_end
from book_project import audit_options, active, project, aux_tree, digest

TYPES = dict(定理="theorem", 定义="definition", 引理="lemma", 推论="corollary",
             命题="proposition", 注="remark", 例="example", 问题="problem",
             公式="equation", 式="equation", 方程="equation", 图="figure", 表="table")
NUMBER = r"(?:[A-Z]\.)?\d+(?:\.\d+)*"
NAMED = re.compile(r"(" + "|".join(TYPES) + r")[ \t~]*(\(?)(" + NUMBER + r")(?!\.\d|[\dA-Za-z])(\)?)")
BARE = re.compile(r"(?:见[ \t~]*|\()(" + NUMBER + r")(?![\dA-Za-z]|\.\d)")
TOKENS = re.compile(r"\\(?:(chapter|appendix)\b|(?:begin|end)\s*\{([^{}]+)\}|label\s*\{([^{}]+)\})")
MATH = re.compile(r"\\begin\{(equation\*?|align\*?|gather\*?|multline\*?|tikzpicture|displaymath|math|alignat\*?|flalign\*?|eqnarray\*?)\}.*?\\end\{\1\}|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\\)(\${1,2}).*?(?<!\\)\2", re.S)


def plan(entry, fls, bare, config, aux_path=None):
    root = entry.parent
    paths, events, issues, mode = project(entry, fls)
    if issues:
        raise ValueError("; ".join(issues))
    aux, auxfiles = aux_tree(aux_path or entry.with_suffix(".aux"))
    if aux_path is None and any(p.stat().st_mtime_ns > entry.with_suffix(".aux").stat().st_mtime_ns
                                for p in paths if p.suffix != ".bib"):
        raise ValueError("source newer than master AUX: rebuild before conversion")
    numbers = defaultdict(list)
    for match in re.finditer(r"\\newlabel\{([^{}]+)\}\{\{", aux):
        i = match.end() - 1
        numbers[match[1]].append(aux[i+1:group_end(aux, i)-1].strip())
    options = json.loads(config.read_text("utf8")) if config else {}
    aliases = {"align": "equation", "gather": "equation", "multline": "equation",
               **options.get("environments", {})}
    scope_map = options.get("scopes", {})
    raw, clean, masked = {}, {}, {}
    for p in paths:
        if p.suffix not in (".tex", ".ltx"):
            continue
        raw[p] = p.read_bytes().decode("utf8")
        clean[p] = active(raw[p])
        text = mask_tex(clean[p], audit_options(root).get("links", {}))
        masked[p] = MATH.sub(lambda m: re.sub(r"[^\r\n]", " ", m[0]), text)
    chapter, stack, refs = 0, [], []
    targets = defaultdict(list)
    for p, start, end in events:
        if p not in raw:
            continue
        name = p.relative_to(root).as_posix()
        def scope():
            return scope_map.get(name, str(chapter))
        def collect(a, b):
            for match in (BARE if bare else NAMED).finditer(masked[p], a, b):
                if bare:
                    kind, num = "", match[1]
                    if match[0].startswith("(") and masked[p][match.end():match.end()+1] != ")":
                        continue
                else:
                    kind, num = TYPES[match[1]], match[3]
                    if bool(match[2]) != bool(match[4]) or (kind == "equation" and not match[2]):
                        continue
                i, j = match.span(1 if bare else 3)
                if raw[p][match.start():match.end()] == match[0]:
                    refs.append((p, name, scope(), kind, num, i, j, match.start()))
        cursor = start
        for token in TOKENS.finditer(clean[p], start, end):
            collect(cursor, token.start())
            cursor = token.end()
            if token[1]:
                chapter += 1
            elif token[2]:
                if token[0].startswith(r"\begin"):
                    stack.append(aliases.get(token[2], token[2]))
                elif stack:
                    stack.pop()
            elif stack and token[3] in numbers:
                label = token[3]
                for n in numbers[label]:
                    targets[scope(), n].append((stack[-1], label))
        collect(cursor, end)
    rows = []
    for p, name, scope, kind, num, i, j, prefix in refs:
        candidates = [(k, lab) for k, lab in targets[scope, num]
                      if k in TYPES.values() and (k == kind or not kind)]
        label = candidates[0][1] if len(candidates) == 1 else None
        if label and (len(numbers[label]) != 1 or not re.fullmatch(r"[-:\w./]+", label)):
            label = None
        rows.append(dict(file=name, line=raw[p].count("\n", 0, i)+1, offset=i, prefix=prefix,
                         scope=scope, kind=kind or "bare", number=num, label=label,
                         candidates=list(map(list, candidates)), context=raw[p][max(0,i-40):j+40], approved=False))
    profile = root / "mathtranslation-audit.json"
    inputs = paths + ([profile] if profile.exists() else []) + auxfiles + ([config] if config else []) + ([Path(fls)] if fls else [])
    return dict(entry=str(entry), mode=mode, bare=bare, hashes={str(p.resolve()):digest(p) for p in inputs}, rows=rows)


def apply_review(current, saved, root, legacy=None):
    selected = []
    for row in saved["rows"]:
        if row.get("approved") is True:
            if not row.get("label"):
                raise ValueError("cannot approve unresolved or ambiguous reference")
            selected.append(row)
            row["approved"] = False
    if current != saved:
        raise ValueError("plan changed or stale: regenerate and review")
    if not selected:
        raise ValueError("no approved changes")
    updates = {}
    for row in reversed(selected):
        path = root / row["file"]
        if path not in updates:
            updates[path] = path.read_bytes().decode("utf8")
        text = updates[path]
        i, n = row["offset"], row["number"]
        if text[i:i+len(n)] != n:
            raise ValueError("offset mismatch")
        cmd = legacy[row["kind"]] + "ref" if legacy else "ref"
        start = row["prefix"] if legacy else i
        updates[path] = text[:start] + "\\" + cmd + "{" + row["label"] + "}" + text[i+len(n):]
    backup = make_backup_root(root) / ("refs-" + uuid.uuid4().hex)
    print("Backup:", backup)
    for p in updates:
        if p.is_symlink() or digest(p) != current["hashes"][str(p)]:
            raise ValueError(f"changed during review: {p}")
        dest = backup / p.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    for source, old_hash in current["hashes"].items():
        if digest(source) != old_hash:
            raise ValueError(f"changed while preparing backup: {source}")
    for p, text in updates.items():
        with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as stream:
            stream.write(text.encode("utf8"))
        shutil.copymode(p, stream.name)
        Path(stream.name).replace(p)
    print("Applied", len(selected))


def make_backup_root(root):
    folder = root / ".review/frozen"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def main(bare=False):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--entry", default="main.tex", type=Path)
    ap.add_argument("--fls")
    ap.add_argument("--config", type=Path)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--plan", type=Path)
    group.add_argument("--apply-plan", type=Path)
    args = ap.parse_args()
    entry = args.entry.resolve()
    try:
        data = plan(entry, args.fls, bare, args.config)
        if args.apply_plan:
            apply_review(data, json.loads(args.apply_plan.read_text("utf-8-sig")), entry.parent)
        elif args.plan:
            with args.plan.open("x", encoding="utf8") as output:
                json.dump(data, output, ensure_ascii=False, indent=2)
            print(len(data["rows"]), "rows for review")
        else:
            print(json.dumps(data["rows"], ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
