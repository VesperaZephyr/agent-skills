"""Track unlinked translation candidates and independent rereads, without editing TeX."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

from audit_bare_references import scan
from book_project import active, digest, project

HEADER = ['file','line','offset','kind','text','context','sha256','scope','decision','evidence']


def inventory(entry, fls=None):
    paths, _, issues, mode = project(entry, fls)
    if issues:
        raise ValueError('; '.join(issues))
    root = entry.resolve().parent
    scripts = [Path(__file__).with_name(n) for n in
               ('audit_bare_references.py','book_project.py','audit_translation_xrefs.py')]
    fingerprint = [mode, [(str(p), digest(p)) for p in list(paths) + scripts]]
    scope = hashlib.sha256(json.dumps(fingerprint).encode()).hexdigest()
    rows = []
    for path in paths:
        if path.suffix.lower() not in {'.tex','.ltx'}:
            continue
        name = path.relative_to(root).as_posix()
        raw = path.read_bytes().decode('utf-8-sig')
        stop = re.search(r'\\(?:endinput\b|end\s*\{document\})', active(raw))
        if stop:
            raw = raw[:stop.start()]
        tail = [digest(path), scope]
        rows.append([name,'1','0','file-review','',''] + tail)
        for hit in scan(path, raw):
            rows.append([name,str(hit['line']),str(hit['start']),'+'.join(hit['kinds']),
                         hit['text'],hit['context']] + tail)
    if not rows:
        raise ValueError('No reviewable inputs')
    return rows


def verify(rows, stream):
    reader = csv.reader(stream)
    if next(reader, None) != HEADER:
        raise ValueError('Unexpected header')
    old = list(reader)
    if [row[:8] for row in old] != rows:
        raise ValueError('Changed scope, stale or missing rows')
    for i, row in enumerate(old, 2):
        allowed = {'reviewed'} if row[3]=='file-review' else {
            'external','nonref','verified-link','source-ambiguity'}
        if len(row)!=10 or row[8] not in allowed or not row[9].strip():
            raise ValueError(f'Unresolved row {i}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entry', type=Path)
    parser.add_argument('--fls')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--out', type=Path)
    mode.add_argument('--check', type=Path)
    args = parser.parse_args()
    try:
        rows = inventory(args.entry, args.fls)
        if args.out:
            with args.out.open('x',encoding='utf-8-sig',newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(HEADER)
                writer.writerows(row+['',''] for row in rows)
        else:
            with args.check.open(encoding='utf-8-sig',newline='') as stream:
                verify(rows, stream)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    print(len(rows), 'rows including file reviews. Verify source and PDF separately.')


if __name__ == '__main__':
    main()
