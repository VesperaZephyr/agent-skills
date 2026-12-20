"""Review literal hierarchical tags and right-margin numbers in a trusted build."""
import argparse
from collections import Counter
from pathlib import Path
import re
from book_project import project, aux_tree
from display_review import BLOCK, MASK
from probe_display_widths import top_rows

NUM = r'\d+(?:\.\d+)+'
TAG = re.compile(r'\\tag\*?\s*\{('+NUM+r')\}')
LABEL = re.compile(r'\\label\s*\{eq:('+NUM+r')\}')


def rows(body):
    # Shield nested alignments, including matrix rows, without hiding outer tags.
    body = re.sub(r'\\begin\{(aligned|alignedat|cases|split|array|\w*matrix|gathered)\}.*?\\end\{\1\}',
                  lambda m: re.sub(r'\\\\', '  ', m[0]), body, flags=re.S)
    for row in top_rows(body):
        row = re.sub(r'^\s*\*?\s*(?:\[[^]]*\])?', '', row)
        if row.strip():
            yield row


def inspect_source(text, name, aux, explicit=False, seen=None):
    issues, tags = [], []
    text = MASK.sub(lambda m: m[0] if m[0] in (r"\\", r"\%") else re.sub(r"[^\r\n]", " ", m[0]), text)
    if seen is None:
        seen = {}
    explicit = explicit or bool(TAG.search(text))
    for block in BLOCK.finditer(text):
        env = block[3] or 'display*'
        body = block[4] if block[3] else (block[1] if block[1] is not None else block[2])
        loc = f'{name}:{text.count(chr(10),0,block.start())+1}'
        if not env.endswith('*') and explicit:
            parts = rows(body) if env in ('align','gather') else [body]
            for i, part in enumerate(parts,1):
                if not re.search(r'\\(?:tag|notag|nonumber)\b',part):
                    issues.append(f'{loc} {env} row {i}: implicit number')
        for tag in TAG.findall(body):
            prefix, n = tag.rsplit('.',1)
            expected = seen.get(prefix,0)+1
            if int(n)!=expected:
                issues.append(f'{loc} expected {prefix}.{expected}, found {tag}')
            seen[prefix]=int(n)
            tags.append(tag)
        for key in LABEL.findall(body):
            if key not in TAG.findall(body):
                issues.append(f'{loc} eq:{key} has no matching tag')
            if aux.get(key)!=key:
                issues.append(f'{loc} eq:{key} AUX={aux.get(key)}')
    return tags, issues


def printed(pdf, edge):
    import pymupdf
    with pymupdf.open(pdf) as doc:
        for page in doc:
            for word in page.get_text('words',sort=True):
                m = re.fullmatch(r'\(('+NUM+r')\)',word[4])
                if m and word[2]>=page.rect.x0+edge*page.rect.width:
                    yield m[1],page.number+1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('entry',type=Path)
    p.add_argument('--fls',type=Path)
    p.add_argument('--pdf',type=Path,required=True)
    p.add_argument('--edge',type=float,required=True,help='minimum x1/page width for right-hand numbers')
    p.add_argument('--explicit',action='store_true',help='all unstarred displays must suppress or tag each number')
    a=p.parse_args()
    if not 0<a.edge<1:
        p.error('edge must be between 0 and 1')
    files,_,issues,_=project(a.entry,a.fls)
    data,_=aux_tree(a.entry.with_suffix('.aux'))
    aux=dict(re.findall(r'\\newlabel\{eq:('+NUM+r')\}\{\{(?:\{)?('+NUM+r')\}',data))
    tags=[]
    seen={}
    for path in files:
        if path.suffix in ('.tex','.ltx'):
            found,notes=inspect_source(path.read_text('utf-8-sig'),path.name,aux,a.explicit,seen)
            tags.extend(found)
            issues.extend(notes)
    actual=list(printed(a.pdf,a.edge))
    numbers=[n for n,page in actual]
    if not tags or not numbers:
        issues.append('No comparable tags or PDF numbers. Check scope, text layer and margin.')
    for n,count in Counter(tags).items():
        if count>1:
            issues.append(f'duplicate source tag {n}, PDF pages {[i for k,i in actual if k==n]}')
    for n in (Counter(tags)-Counter(numbers)):
        issues.append(f'PDF missing {n}')
    for n in (Counter(numbers)-Counter(tags)):
        issues.append(f'PDF extra {n} pages {[i for k,i in actual if k==n]}')
    if tags!=numbers:
        i=next((j for j,(x,y) in enumerate(zip(tags,numbers)) if x!=y),min(len(tags),len(numbers)))
        issues.append(f'first sequence difference at {i+1}: TeX {tags[i:i+3]} PDF {actual[i:i+3]}')
    print(f'source={len(tags)} AUX eq:n={len(aux)} PDF={len(actual)} review={len(issues)}')
    for issue in issues:
        print(issue)
    return int(bool(issues))


if __name__=='__main__':
    raise SystemExit(main())
