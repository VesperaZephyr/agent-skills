"""Compare source-derived vertical strand counts and panel words with a vector PDF."""
import argparse, json, unicodedata
import pymupdf
from check_label_collisions import flatten

def named_edges(panel):
    """Literal TikZ straight connections only. Resolve macros and styles separately."""
    import re
    panel = re.sub(r'(?<!\\)%[^\n]*', '', panel)
    edges = set()
    for opts, a, b in re.findall(
            r'\\draw\s*\[([^\]]*)\]\s*\(([\w.-]+)\)\s*--\s*'
            r'(?:node\s*(?:\[[^\]]*\])?\s*\{[^;]*?\}\s*)?\(([\w.-]+)\)\s*;', panel):
        flags = {x.strip() for x in opts.split(',')}
        if '->' in flags:
            edges.add((a,b))
        if '<-' in flags:
            edges.add((b,a))
    return edges


def inspect(page, spec):
    box = pymupdf.Rect(spec['rect'])
    if box.is_empty or box.is_infinite or not page.rect.contains(box) or page.rotation:
        raise ValueError('Use a valid unrotated physical page and crop in PDF points')
    probes = spec.get('cuts', [])
    labels = spec.get('words', [])
    if not probes and not labels:
        raise ValueError('Empty check')
    segments = []
    for path in page.get_drawings() if probes else []:
        if path.get('color') is None or not box.intersects(path['rect'] + (-.1,-.1,.1,.1)):
            continue
        for item in path['items']:
            if item[0]=='c':
                segments.extend(flatten(*item[1:5]))
            elif item[0]=='l':
                segments.append(item[1:3])
    result = {'id':spec['id'], 'cuts':[], 'ok':True}
    for x, expected in probes:
        if not box.x0<x<box.x1 or expected<1:
            raise ValueError('Use interior cuts with a positive expected count')
        ys = []
        for a,b in segments:
            if min(a[0],b[0]) <= x < max(a[0],b[0]):
                y = a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
                if box.y0<y<box.y1:
                    ys.append(round(y,2))
        result['cuts'].append([x, expected, sorted(ys)])
        result['ok'] &= len(ys)==expected
    norm = lambda w: unicodedata.normalize('NFKC',w)
    words = [norm(w[4]) for w in page.get_text('words',clip=box)]
    result['missing']=[]
    for label in labels:
        if norm(label) in words:
            words.remove(norm(label))
        else:
            result['missing'].append(label)
            result['ok']=False
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf')
    parser.add_argument('spec')
    args=parser.parse_args()
    with open(args.spec,encoding='utf-8-sig') as fp:
        specs=json.load(fp)
    with pymupdf.open(args.pdf) as doc:
        if not specs or any(not 1<=s['page']<=len(doc) for s in specs):
            parser.error('Provide checks for existing physical pages')
        rows=[inspect(doc[s['page']-1],s) for s in specs]
    print(json.dumps(rows,indent=2))
    raise SystemExit(int(any(not r['ok'] for r in rows)))

