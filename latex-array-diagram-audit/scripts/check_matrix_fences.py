"""PDF matrix fence and node overlap triage. Requires PyMuPDF."""
import argparse,itertools,json,hashlib
from pathlib import Path
import pymupdf as f

def inspect(p):
    glyphs=[(c['c'],f.Rect(c['bbox'])) for b in p.get_text('rawdict')['blocks'] for l in b.get('lines',[]) for s in l['spans'] for c in s['chars'] if not c['c'].isspace()]
    boxes=[]
    unmatched=0
    for i,(ch,r) in enumerate(glyphs):
        if ch!='⎛': continue
        left=next((u for c,u in glyphs[i+1:] if c=='⎝' and abs(u.x0-r.x0)<.7 and u.y0>r.y0),None)
        right=next((u for c,u in glyphs[i+1:] if c=='⎞' and abs(u.y0-r.y0)<.7 and u.x0>r.x0),None)
        if left is None or right is None or not any(c=='⎠' and abs(u.x0-right.x0)<.7 and abs(u.y0-left.y0)<.7 for c,u in glyphs):
            unmatched+=1
            continue
        boxes.append(f.Rect(r.x0,r.y0,right.x1,left.y1))
    def coords(r):return [round(x,2) for x in r]
    flags=[]
    for a,b in itertools.combinations(boxes,2):
        if (a&b).get_area()>6 and not (a.contains(b) or b.contains(a)):
            flags.append(['fence-overlap',coords(a),coords(b)])
    for a in boxes:
        for c,r in glyphs:
            if c in '⎛⎜⎝⎞⎟⎠':continue
            if (a&r).get_area()>3 and (r.y0<a.y0-2 or r.y1>a.y1+2):
                flags.append(['cross-boundary',coords(a),c,coords(r)])
    return dict(page=p.number+1,boxes=list(map(coords,boxes)),unmatched=unmatched,flags=flags)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    with f.open(a.pdf) as d:rows=[inspect(p) for p in d]
    with a.out.open('x',encoding='utf8') as out:
        json.dump(dict(sha256=hashlib.sha256(a.pdf.read_bytes()).hexdigest(),pages=rows),out,ensure_ascii=False)
    print('boxes',sum(len(r['boxes']) for r in rows),'flagged pages',[r['page'] for r in rows if r['flags']])
    if not any(r['boxes'] for r in rows):raise SystemExit('No supported segmented parentheses: inspect manually')
