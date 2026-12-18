"""Triage matrix-like delimiters. PyMuPDF; fontTools enables embedded CFF ink bounds."""
import argparse
import hashlib
import io
import itertools
import json
import re
from pathlib import Path


import pymupdf as f


PARTS = dict(zip("⎛⎜⎝⎞⎟⎠", ("Ltop","Lext","Lbot","Rtop","Rext","Rbot")))
PARTS.update(zip("\uf8eb\uf8ec\uf8ed\uf8f6\uf8f7\uf8f8", list(PARTS.values())))
KIND = {"tp":"top","bt":"bot","ex":"ext"}

def _cff(doc, xref):
    cache = doc.__dict__.setdefault("_matrix_font_bounds", {})
    if xref not in cache:
        table = {}
        try:
            from fontTools.cffLib import CFFFontSet
            from fontTools.pens.boundsPen import BoundsPen
            data = doc.extract_font(xref)[3]
            fonts = CFFFontSet()
            fonts.decompile(io.BytesIO(data), None)
            font = fonts[0]
            scale = font.FontMatrix[0]
            for gid,name in enumerate(font.charset):
                pen = BoundsPen(None)
                font.CharStrings[name].draw(pen)
                if pen.bounds:
                    table[gid] = (name,tuple(x*scale for x in pen.bounds))
        except Exception as exc:
            cache[xref] = ({},type(exc).__name__)
        else:
            cache[xref] = (table,None)
    return cache[xref]

def _glyphs(page, notes):
    tables = {}
    for xref,ext,_,base,*_ in page.get_fonts():
        key = base.split('+')[-1]
        if ext!='cff' or not re.search(r'(?:CMEX|LMEX|MTEX)',key,re.I):
            continue
        table,error = _cff(page.parent,xref)
        if error:
            notes.add(key+': CFF unavailable ('+error+')')
        if key in tables and tables[key]!=table:
            notes.add(key+': ambiguous font subsets')
            table={}
        tables[key]=table
    for span in page.get_texttrace():
        if span['type']==3:
            continue
        font=span['font'].split('+')[-1]
        table=tables.get(font,{})
        for u,gid,(x,y),bbox in span['chars']:
            c=chr(u) if 0<=u<=0x10ffff else '\ufffd'
            if c.isspace():
                continue
            part=PARTS.get(c)
            box=f.Rect(bbox)
            if gid in table and span['dir']==(1.,0.):
                name,(l,b,r,t)=table[gid]
                size=span['size']
                box=f.Rect(x+l*size,y-t*size,x+r*size,y-b*size)
                m=re.fullmatch(r'paren(left|right)(tp|bt|ex|[bB]igg?)',name)
                if m:
                    part=m[1][0].upper()+KIND.get(m[2],'single')
            elif c in PARTS and ord(c)>=0xF800:
                notes.add(font+': approximate private-use metrics')
            yield c,box,part

def _pair(parts):
    # Match in physical order. Nearest compatible opener wins for nested pairs.
    sides=[]
    missing=[]
    for side in 'LR':
        tops=[]
        for kind,r in sorted(parts,key=lambda v:v[1].y0):
            if kind==side+'top':
                tops.append(r)
            elif kind==side+'bot':
                for i in reversed(range(len(tops))):
                    if abs(tops[i].x0-r.x0)<.7:
                        sides.append((side,'segmented',tops.pop(i)|r))
                        break
                else:
                    missing.append(r)
            elif kind==side+'single':
                sides.append((side,'single',r))
        missing.extend(tops)
    opens=[]
    pairs=[]
    for side,kind,r in sorted(sides,key=lambda v:v[2].x0):
        if side=='L':
            opens.append((kind,r))
            continue
        for i in reversed(range(len(opens))):
            k,l=opens[i]
            if k==kind and max(abs(l.y0-r.y0),abs(l.y1-r.y1))<.75:
                pairs.append((kind,l|r))
                opens.pop(i)
                break
        else:
            missing.append(r)
    missing.extend(r for _,r in opens)
    return pairs,missing

def coords(r):
    return [round(x,2) for x in r]

def _clearances(pairs, threshold):
    # Rectangle distances are conservative near curved tips. Never auto-edit.
    for (k,a),(j,b) in itertools.combinations(pairs,2):
        if k!=j or k!='segmented':
            continue
        dx=max(a.x0-b.x1,b.x0-a.x1)
        dy=max(a.y0-b.y1,b.y0-a.y1)
        if dx<0 and 0<=dy<threshold:
            yield ['vertical',round(dy,3),coords(a),coords(b)]
        elif dy<0 and 0<=dx<threshold:
            yield ['horizontal',round(dx,3),coords(a),coords(b)]

def inspect(p, min_gap=2.0):
    notes=set()
    glyphs=list(_glyphs(p,notes))
    pairs,missing=_pair([(k,r) for _,r,k in glyphs if k])
    boxes=[r for _,r in pairs]
    flags=[]
    for a,b in itertools.combinations(boxes,2):
        if (a&b).get_area()>6 and not (a.contains(b) or b.contains(a)):
            flags.append(['fence-overlap',coords(a),coords(b)])
    for a in boxes:
        for c,r,k in glyphs:
            if k or r.y1<a.y0 or r.y0>a.y1 or r.x1<a.x0 or r.x0>a.x1:
                continue
            if (a&r).get_area()>3 and (r.y0<a.y0-2 or r.y1>a.y1+2):
                flags.append(['cross-boundary',coords(a),c,coords(r)])
    return dict(page=p.number+1,boxes=list(map(coords,boxes)),kinds=[k for k,_ in pairs],
                unmatched=len(missing),unmatched_boxes=list(map(coords,missing)),
                notes=sorted(notes),flags=flags,near=list(_clearances(pairs,min_gap)))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--min-gap',type=float,default=2.0,
                    help='Report smaller gaps between segmented pairs in PDF points (default 2)')
    a=ap.parse_args()
    if not 0<=a.min_gap<float('inf'):
        ap.error('--min-gap must be finite and non-negative')
    with f.open(a.pdf) as d:rows=[inspect(p,a.min_gap) for p in d]
    with a.out.open('x',encoding='utf8') as out:
        json.dump(dict(min_gap=a.min_gap,sha256=hashlib.sha256(a.pdf.read_bytes()).hexdigest(),pages=rows),out,ensure_ascii=False)
    print('boxes',sum(len(r['boxes']) for r in rows),'flagged pages',[r['page'] for r in rows if r['flags']])
    if not any(r['boxes'] for r in rows):raise SystemExit('No supported large parentheses: inspect manually')


    print('segmented',sum(r['kinds'].count('segmented') for r in rows),
          'unmatched sides or fragments',sum(r['unmatched'] for r in rows),
          'near pages',[r['page'] for r in rows if r['near']])
    for note in sorted({n for r in rows for n in r['notes']}):
        print('Warning:',note)
