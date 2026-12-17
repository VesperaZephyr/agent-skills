"""Inventory literal matrix shapes and simple macros. Consecutive matrices are product candidates only."""
import argparse,json,re,hashlib
from pathlib import Path
matrix=re.compile(r'\\begin\{((?:[pbBvV]|small)?matrix)\}(.*?)\\end\{\1\}',re.S)
def shape(m):
    body=m[2].strip()
    if '\\begin' in body or '\\multicolumn' in body:return None
    rows=[re.split(r'(?<!\\)&',r) for r in re.split(r'\\\\(?:\[[^\]]*\])?',body) if r.strip()]
    if not rows or len(set(map(len,rows)))!=1:return None
    return [len(rows),len(rows[0])]
def scan(paths):
    data={p:re.sub(r'(?<!\\)%[^\n]*','',p.read_text('utf-8-sig')) for p in paths}
    macros={}
    for t in data.values():
        for m in matrix.finditer(t):
            d=re.search(r'\\(?:newcommand|renewcommand|def)\s*\{?(\\[a-zA-Z]+)\}?\s*\{\s*$',t[:m.start()])
            if d and t[m.end():].lstrip().startswith('}'):
                k=d[1]
                macros[k]=shape(m) if k not in macros else None
    out=[]
    for p,t in data.items():
        tokens=[(m.start(),m.end(),shape(m)) for m in matrix.finditer(t)]
        tokens.extend((m.start(),m.end(),macros[m[0]]) for m in re.finditer(r'\\[A-Za-z]+',t) if m[0] in macros)
        prev=None
        for i,j,size in sorted(tokens):
            row=dict(file=p.name,line=t.count('\n',0,i)+1,shape=size,tex=t[i:j])
            if not size:row['review']='unparsed'
            if prev and not t[prev[0]:i].strip() and size and prev[1] and prev[1][1]!=size[0]:
                row['mismatch']=[prev[1],size]
            out.append(row)
            prev=j,size
    return out
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('inputs',nargs='+',type=Path)
    ap.add_argument('--out',required=True,type=Path)
    a=ap.parse_args()
    rows=scan(a.inputs)
    with a.out.open('x',encoding='utf8') as fp:
        json.dump(dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in a.inputs},rows=rows),fp,ensure_ascii=False,indent=1)
    print(len(rows),'tokens',[(r['file'],r['line'],r['mismatch']) for r in rows if 'mismatch' in r])
    if not rows:raise SystemExit('No supported matrices')
