"""Regression on the original and corrected 357-page retypesets, not the scan."""
import sys
from pathlib import Path
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import argparse, zipfile
from check_diagram_panels import inspect, pymupdf, named_edges
from check_label_collisions import flatten, seg_rect_hit

def cases():
    yield dict(id='braid',page=348,rect=[70,100,410,166],cuts=[[147,4],[201,4],[297,4],[335,4]])
    for name,x,words in [('upper',70,'A• d i f c'),('lower',235,'Y• q g j p')]:
        yield dict(id=name,page=348,rect=[x,266,x+165,390],
                   words=('qg fd pj ic '+words).split())

def missing(tex):
    import re
    blocks = re.findall(r'\\begin\{tikzpicture\}(.*?)\\end\{tikzpicture\}',tex,re.S)
    rim = {('X','D'),('D','B'),('B','C'),('C','X')}
    result = []
    for name,center,spokes in [('upper','A',['DO','OX','OB','CO']),
                               ('lower','Y',['OD','XO','BO','OC'])]:
        panel, = [b for b in blocks if '{'+name+' cap}' in b]
        edges = {(a.replace(center,'O'),b.replace(center,'O')) for a,b in named_edges(panel)}
        result.append((rim | set(map(tuple,spokes))) - edges)
    print('Missing directed edges:',result)
    return result

def run(doc):
    if len(doc)!=357 or not doc[347].search_for('upper cap'):
        raise ValueError('Different pagination or edition. Relocate and review panel crops.')
    rows=[inspect(doc[347],s) for s in cases()]
    print(rows)
    return [r['ok'] for r in rows]

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before_zip')
    parser.add_argument('after_pdf')
    parser.add_argument('after_tex')
    args=parser.parse_args()
    with zipfile.ZipFile(args.before_zip) as z:
        if missing(z.read('chapters/ch11.tex').decode()) != [{('D','B')},{('B','C')}]:
            raise RuntimeError('Old cap defects missed')
        name,=[n for n in z.namelist() if n.endswith('Iversen).pdf')]
        with pymupdf.open(stream=z.read(name),filetype='pdf') as doc:
            if any(run(doc)):
                raise RuntimeError('Expected all three old panels to be flagged')
    with pymupdf.open(args.after_pdf) as doc:
        if not all(run(doc)):
            raise RuntimeError('Corrected panels failed')
    with open(args.after_tex,encoding='utf8') as fp:
        if any(missing(fp.read())):
            raise RuntimeError('Revised cap edge missing')
    curve=list(flatten((0,0),(0,10),(10,10),(10,0)))
    def hits(box):
        return any(seg_rect_hit(a,b,box) for a,b in curve)
    if hits((4,-1,6,1)) or not hits((4,7,6,8)):
        raise RuntimeError('Curve/chord confusion')
    print('PASS: old and new panels, chord false hit and arc contact')

