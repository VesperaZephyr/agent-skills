"""Measure candidate continuations using the project's TeX engine in a trusted scratch build."""
import argparse,csv,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from display_review import MASK
from book_project import project

ENV=re.compile(r'\\begin\{(align\*|aligned|split)\}(?:\[[^\]]*\])?(.*?)\\end\{\1\}',re.S)
INDENT=re.compile(r'^(?:\\(?:qquad|quad)\b\s*|\\[,;:! ]\s*)+')
OP=re.compile(r'(?:[+\-]|\\(?:cdot|times|wedge|vee|otimes|oplus|cup|cap|setminus|circ|pm|mp)\b)')
def top_rows(body):
    depth=start=0
    for m in re.finditer(r'\\\\|\\[{}]|[{}]',body):
        if m[0]=='{':depth+=1
        elif m[0]=='}':depth-=1
        elif m[0]==r'\\' and depth==0:
            yield body[start:m.start()]
            start=m.end()
    yield body[start:]


def local_width(prefix):
    """Known fraction for literal parboxes and minipages. Never assume arbitrary boxes use the full measure."""
    # Track unmatched opening braces, ignoring escaped braces.
    stack=[]
    for match in re.finditer(r'\\[{}\\]|[{}]',prefix):
        if match[0]=='{':stack.append(match.start())
        elif stack and match[0]=='}':stack.pop()
    width=1.
    for i in stack:
        match=re.search(r'\\parbox(?:\[[^]]*\]){0,3}\{(\d*\.?\d*)\\(textwidth|linewidth)\}\s*$',prefix[max(0,i-120):i])
        if match:
            value=float(match[1] or 1)
            width=value if match[2]=='textwidth' else width*value
    # Track unclosed minipage environments with literal fractional widths.
    mp_stack=[]
    for m in re.finditer(r'\\begin\{minipage\}(?:\[[^]]*\]){0,3}\{(\d*\.?\d*)\\(textwidth|linewidth)\}|\\end\{minipage\}',prefix):
        if m[0].startswith(r'\end'):
            if mp_stack:
                mp_stack.pop()
        else:
            mp_stack.append((float(m[1] or 1), m[2]))
    for value, unit in mp_stack:
        width = value if unit == 'textwidth' else width * value
    return width


def candidates(text):
    code=MASK.sub(lambda m:m[0] if m[0] in (r'\%',r'\\') else re.sub('[^\n]',' ',m[0]),text)
    for env in ENV.finditer(code):
        body=env[2]
        if re.search(r'\\(?:begin|end|intertext|shortintertext|tag|label|notag|input|include|write|footnote|verb|displaybreak)\b|\\\\\s*[\[*]',body):
            continue
        rows=[r.strip() for r in top_rows(body) if r.strip()]
        if len(rows)<2 or any(r.count('&')!=1 for r in rows):continue
        groups=[]
        for i,r in enumerate(rows):
            left,right=map(str.strip,r.split('&'))
            tail=INDENT.sub('',right)
            if (not left and groups and not re.search(r'[,.;:]$',groups[-1][2])
                and (OP.match(tail) or (tail!=right and tail.startswith(r'\left(')))):
                groups[-1][1]=i+1
                groups[-1][2]+= ' '+tail
            else:
                groups.append([i+1,i+1,right])
        for start,end,right in groups:
            if end==start:continue
            yield dict(local_width=local_width(code[:env.start()]),line=code.count('\n',0,env.start())+1,first=start,last=end,
                       lhs=[r.split('&')[0] for r in rows],rhs=right,
                       proposed=rows[start-1].split('&')[0]+'&'+right)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('entry',type=Path)
    ap.add_argument('--fls',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--log',type=Path)
    a=ap.parse_args()
    import hashlib,json
    entry=a.entry.resolve()
    paths,_,issues,_=project(entry,a.fls)
    if issues:ap.error(str(issues))
    items=[]
    for p in paths:
        if p.suffix=='.tex':
            for row in candidates(p.read_text(encoding='utf-8-sig')):
                items.append(dict(file=str(p.relative_to(entry.parent)),**row))
    pre=entry.read_text(encoding='utf-8-sig').split(r'\begin{document}')[0]
    key=hashlib.sha256((pre+json.dumps(items,ensure_ascii=False)).encode()).hexdigest()[:16]
    if not a.log:
        lines=[pre,r'\begin{document}',r'\newdimen\ReviewLeft',r'\typeout{DISPLAYKEY='+key+'}']
        for i,r in enumerate(items):
            lines.append(r'\ReviewLeft=0pt')
            for l in set(r['lhs']):
                lines.append(r'\setbox0=\hbox{$\displaystyle '+l+r'$}\ifdim\wd0>\ReviewLeft\ReviewLeft=\wd0\fi')
            lines.append(r'\setbox0=\hbox{$\displaystyle {}'+r['rhs']+r'$}')
            lines.append(r'\typeout{DW'+str(i)+r'=\number\dimexpr\ReviewLeft+\wd0\relax/\number\linewidth}')
        lines.append(r'\end{document}')
        with a.out.open('x',encoding='utf8') as f:f.write('\n'.join(lines))
    else:
        log=a.log.read_text(encoding='utf8',errors='replace')
        if 'DISPLAYKEY='+key not in log or re.search(r'(?:^!|^[^\s:]+:\d+: )',log,re.M) or 'Here is how much' not in log:ap.error('stale or failed TeX probe')
        sizes=re.findall(r'^DW(\d+)=(\d+)/(\d+)',log,re.M)
        if len(sizes)!=len(items):ap.error('incomplete probe')
        with a.out.open('x',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames='file line first last local_width width_pt fraction decision proposed'.split(),extrasaction='ignore')
            w.writeheader()
            for i,x,y in sizes:
                frac=int(x)/(int(y)*items[int(i)]['local_width'])
                w.writerow(dict(items[int(i)],width_pt=round(int(x)/65536,2),fraction=round(frac,3),
                                decision='review_join' if frac<=.96 else 'check_break'))
    print(len(items),'candidate groups')
if __name__=='__main__':main()
