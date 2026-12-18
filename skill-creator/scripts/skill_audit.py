"""Read-only engineering checks. No imports from inspected skills."""
import re
import fnmatch
from pathlib import Path
from urllib.parse import unquote, urlsplit
import yaml
from markdown_it import MarkdownIt

MD = MarkdownIt()
LOCAL = re.compile(r'(?i)(?<![\w?])(?:[a-z]:[\\/](?!/)|/(?:Users|home)/|work[b]uddy\b)')
RESOURCE = re.compile(r'(?<![\w/-])(?:scripts/[\w./-]+?\.py|tools/[\w./-]+?\.py|references/[\w./-]+?\.md|assets/[\w./-]+)(?![\w-])')
CONTROL = re.compile(r'[\x00-\x09\x0b-\x1f\x7f-\x9f]')


def files(root):
    for p in sorted(root.iterdir()):
        if p.name in {'.git', '__pycache__', '.venv', '.pytest_cache'} or p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
            continue
        if p.is_dir():
            yield from files(p)
        elif p.is_file():
            yield p


def anchors(path):
    content = path.read_text('utf-8', errors='replace')
    result = set(re.findall(r"""(?:id|name)=["']([^"']+)["']""", content))
    tokens = MD.parse(content)
    for i, t in enumerate(tokens):
        if t.type != 'heading_open':
            continue
        title = ''.join(x.content for x in tokens[i+1].children if x.type in ('text', 'code_inline', 'image'))
        slug = re.sub(r'[^\w -]', '', title.lower()).replace(' ', '-')
        key, n = slug, 0
        while key in result:
            n += 1
            key = f'{slug}-{n}'
        result.add(key)
    return result


def links(p, content, cache):
    for t in MD.parse(content):
        for x in t.children or []:
            if x.type not in ('link_open', 'image'):
                continue
            url = x.attrGet('href' if x.type == 'link_open' else 'src')
            if url.startswith('/') or re.match(r'^\w+:', url):
                continue
            u = urlsplit(url)
            target = p.parent / unquote(u.path) if u.path else p
            if not target.exists():
                yield 'LINK', url
            elif u.fragment and target.suffix.lower() in ('.md', '.markdown') and target.is_file():
                if target not in cache:
                    cache[target] = anchors(target)
                if unquote(u.fragment) not in cache[target]:
                    yield 'ANCHOR', url


def requires_lf(p, root):
    lf = False
    for d in reversed(p.parents):
        attr = d / '.gitattributes'
        if not attr.is_file():
            continue
        for line in attr.read_text('utf-8-sig', errors='replace').splitlines():
            parts = line.split()
            if not parts or parts[0].startswith('#'):
                continue
            pattern = parts[0]
            if fnmatch.fnmatchcase(p.relative_to(d).as_posix() if '/' in pattern else p.name, pattern.lstrip('/')):
                for option in parts[1:]:
                    if option.startswith(('eol=', '-eol', '!eol')) or option in ('binary', '-text'):
                        lf = option == 'eol=lf'
    return lf


def strings(obj, seen):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, (list, dict)) and id(obj) not in seen:
        seen.add(id(obj))
        for item in (obj.values() if isinstance(obj, dict) else obj):
            yield from strings(item, seen)


def resources(main):
    # Preserve paragraph boundaries and wrapped prose. A local use in a later
    # sentence remains independently actionable even for the same filename.
    owner = re.compile(r"(?i)(?<![\w-])[$]?([\w-]+)\s+skill\b(?:(?!\bskill\b)[^;。!?])*?\b(?:use|read|see|run)\s+its\s+")
    for clause in re.split(r"\n\s*\n|[;。!?]|\.(?=\s)|\n(?=\s*(?:[-*+] |python\s))", main.replace("\\", "/").replace(chr(96), "")):
        for match in RESOURCE.finditer(clause):
            prefix = clause[:match.start()]
            scope = owner.search(prefix)
            peer = scope[1] if scope and not re.search(r"\b(?:local|our|this skill)\b", prefix[scope.end():], re.I) else ''
            yield peer, match[0].rstrip('.')


def audit(root):
    root = Path(root).absolute()
    entry = root / 'SKILL.md'
    findings, cache = [], {}

    def report(code, where, detail='', warn=False):
        findings.append(f"[{'WARN' if warn else 'ERROR'}] {code} {where} {detail}".rstrip())

    if not entry.is_file():
        return findings
    main = entry.read_text('utf-8-sig', errors='replace')
    readme = root / 'README.md'
    inventory = readme.read_text('utf-8-sig', errors='replace') if readme.exists() else None
    parts = re.split(r'(?m)^---[ \t]*$', main, maxsplit=2)
    if len(parts) == 3:
        # splitlines() would swallow vertical tabs and several other controls.
        for n, line in enumerate(main.split('\n'), 1):
            if CONTROL.search(line):
                report('CONTROL', f'SKILL.md:{n}', repr(CONTROL.search(line)[0]))
        try:
            data = yaml.safe_load(parts[1])
            if isinstance(data, dict):
                meta = data.get('metadata', {})
                if not isinstance(meta, dict) or type(meta.get('agent_created', False)) is not bool:
                    report('METADATA', 'SKILL.md', 'expected mapping and boolean metadata.agent_created')
                for k in ('name', 'description'):
                    if not isinstance(data.get(k), str) or not data[k].strip():
                        report('EMPTY', 'SKILL.md', k)
                if any(CONTROL.search(s) for s in strings(data, set())):
                    report('DECODED_CONTROL', 'SKILL.md', 'check YAML escapes including TAB')
        except yaml.YAMLError:
            pass  # basic validation reports syntax
        if len(parts[2].splitlines()) - 1 > 250:
            report('LONG_BODY', 'SKILL.md', 'split into references', True)

    for peer, ref in sorted(set(resources(main))):
        if peer and peer != root.name:
            sibling = root.parent / peer
            if not (sibling / 'SKILL.md').is_file() or not (sibling / ref).is_file():
                report('PEER_RESOURCE', peer, ref, True)
            continue
        if not (root / ref).exists():
            alt = ('scripts/' if ref.startswith('tools/') else 'tools/') + ref.split('/', 1)[1]
            if ref.startswith(('tools/', 'scripts/')) and (root / alt).is_file():
                report('PATH_MISMATCH', ref, 'found ' + alt)
            else:
                report('MISSING', ref)

    for p in files(root):
        rel = p.relative_to(root).as_posix()
        if rel.startswith(('scripts/', 'references/', 'tests/')):
            if inventory is not None and rel not in inventory and p.name not in inventory:
                report('README_OMISSION', rel, warn=True)
            if not rel.startswith('tests/') and rel not in main:
                report('ORPHAN', rel, warn=True)
            if rel.startswith('scripts/') and p.match('test_*.py'):
                report('TEST_LOCATION', rel, 'move to tests/ or rename')
        raw = p.read_bytes()
        if b'\0' in raw and p != entry:
            continue
        try:
            content = raw.decode('utf-8-sig')
        except UnicodeError:
            if p.suffix.lower() in ('.md', '.py', '.yaml', '.yml'):
                report('ENCODING', rel)
            continue
        if '\r' in content:
            rest = content.replace('\r\n', '')
            kind = 'MIXED' if '\n' in rest or '\r' in rest else 'CRLF'
            lf = requires_lf(p, root)
            report(kind, rel, 'eol=lf conflict' if lf else '', not lf)
        if p.suffix.lower() in ('.md', '.markdown'):
            for code, url in links(p, content, cache):
                report(code, rel, url)
            for peer in sorted(set(re.findall(r'(?:\.\./)+([\w-]+)/', content))):
                if not (root.parent / peer / 'SKILL.md').is_file() and not (root / peer).is_dir() and not (p.parent.parent / peer).is_dir():
                    report('UNKNOWN_PEER', rel, peer, True)
        exempt = rel.startswith('tests/fixtures/') or (rel.startswith('references/') and '<!-- local-appendix:' in content[:300])
        for n, line in enumerate(content.splitlines(), 1):
            if p == entry and len(line) > 400:
                report('LONG_LINE', f'{rel}:{n}', len(line), True)
            if p.suffix.lower() == '.json':
                line = re.sub(r'\$[^$]*\$|\\\\\(.*?\\\\\)|\\\\\[.*?\\\\\]', '', line)
            if not exempt and LOCAL.search(line):
                report('LOCAL_PATH', f'{rel}:{n}', LOCAL.search(line)[0])
    return findings
