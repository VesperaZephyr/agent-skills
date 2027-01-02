"""Review unlinked prose. No automatic edits. See references/crossref.md."""
import argparse, csv, re, hashlib
from pathlib import Path
from book_project import active, digest, project

obj = r"(?:theorems?|lemmas?|definitions?|corollary|corollaries|claims?|remarks?|propositions?|examples?|observations?|pictures?|figures?|chapters?|sections?|appendix|proofs?|cases?|steps?|parts?|exercises?|equations?|formulas?)"
num = r"(?:[A-Z]?\d+(?:\.\d+)*(?:[-–]\d+)?\*?|[IVXLCDM]+|[A-Z])"
rules = {
 "qualified": r"(?<![\w.])(?:[IVXLCDM]+(?:\.\s*|[ ~]+)\d+\.\d+(?:\.[ivxlcdm]+)?|\d+\.\d+\.[ivxlcdm]+)\b",
 "numbered": rf"\b(?i:{obj}|Th\.|Prop\.|Ch\.|Fig\.|Sec\.|Lem\.)[\s~]+{num}\b",
 "relative": rf"\b(?i:(?:the |this |that |our )?(?:last|preceding|next|following|above|previous|first|second|same|earlier) {obj}|(?:the|this|that) {obj}|{obj} (?:above|below)|(?:beginning of|introduction to) this (?:chapter|section)|previous one|the algebraic case|above|below)\b".replace(" ",r"[\s~]+"),
 "named": r"\b[A-Z][\w-]+['’]s\s+(?i:theorem|lemma|formula)\b",
 "item": r"(?<![\w\\])(?:\((?:[a-z]|[ivxlcdm]+|\d+)\)|(?:[a-z]|[ivxlcdm]+)\))(?!\w)",
 "locator": r"(?<![\w.:])(?:[A-Z]?\d+(?:\.\d+)+(?:[-–]\d+)?|[IVX]+\.[a-z])\b",
 "series": r"(?<!\w)(?:and|or|to|,|--)\s+([IVX]+|\d+)\b",
 "roman": r"(?<![\w\\])(?:II+|IV|VI*|IX|X|I)(?!\w)",
 "section": r"(?:\\S|§)[~\s]*\d+(?:\.\d+)*",
 "bare": r"\b(?:Corollary|Lemma|Theorem)\b",
 "cjk": r"(?:定理|引理|推论|例|命题|公式|习题|图|表)\s*~?\s*[\d.]+|第[一二三四五六七八九十\d]+[章节]|(?:上述|下述|前一|后一)(?:定理|引理|命题|推论)"
}
cmd = re.compile(r"\\(hyperlink|hyperref|href|gtmref|label|index|cite\w*|(?:auto|eq|page|c|C|chap|sec|thm|lem|def|prop|cor|rem|ex|fig)?ref|hypertarget|tag|url|bookmark|pdfbookmark|pageref|mtparalabel)\b\*?")
def group(t,i,l,r):
    while i<len(t) and t[i].isspace(): i+=1
    if t[i:i+1]!=l: return i
    depth=1
    for m in re.finditer(r"\\.|[{}\[\]]",t[i+1:]):
        depth+=(m[0]==l)-(m[0]==r)
        if not depth: return i+1+m.end()
    return i

def mask(t):
    spans=[]
    for m in cmd.finditer(t):
        i=m.end()
        while t[i:].lstrip().startswith('['):
            j=group(t,i,'[',']')
            if j==i: break
            i=j
        for _ in range(2 if m[1] in ('hyperlink','href','gtmref','pdfbookmark') else 1):
            i=group(t,i,'{','}')
        spans.append((m.start(),i))
    for m in re.finditer(r"\\(?:sechead|secmark|chapterhead|begin\{ka(?:thm|dispb?)\}(?:\[[^\]]*\])?(?:\{[^{}]*\})?)(?:\{[A-Z]?\d[.\d]*\})|\\kaitemb?(?:\[[^]]*\])?\{\\uline\{[^{}]*\}\}|\\(?:draw|path)\b[^;]*;|\\(?:vspace|hspace)\{[^}]*\}",t):
        spans.append(m.span())
    spans.extend(m.span() for m in re.finditer(r"\\kaitem\{[\d.A-Z]+\}|\\begin\{kathmstar\}\{[A-Za-z]+ [\d.A-Z]+\}",t))
    a=list(t)
    for i,j in spans: a[i:j]=re.sub(r'\S',' ',t[i:j])
    return ''.join(a)

def hits(t):
    u=mask(active(t))
    math=[m.span() for m in re.finditer(r"(?s)\\\(.+?\\\)|\\\[.+?\\\]|(?<!\\)\$\$.*?\$\$|(?<!\\)\$(?:\\.|[^$])*?\$|\\begin\{(equation\*?|align\*?|tikzcd|gather\*?|kadispb?)\}.*?\\end\{\1\}",active(t))]
    for k,rx in rules.items():
        for m in re.finditer(rx,u):
            i,j=m.span()
            if '\n\n' in t[i:j] or len(t[i:j])>90 or t[i:j]!=u[i:j]: continue
            if k in ('item','roman','series') and any(l<=i<h for l,h in math): continue
            if k=='locator' and re.match(r'\\(?:base|line|text)|em|pt|cm',t[j:]): continue
            yield i,j,k

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('entry',type=Path)
    ap.add_argument('--fls')
    ap.add_argument('--tex-option', action='append', default=[], help='verified system option filename e.g. leqno.clo')
    g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--out',type=Path)
    g.add_argument('--check',type=Path)
    a=ap.parse_args()
    files,_,issues,mode=project(a.entry,a.fls)
    # Resolve only explicit, simple class options in a TeX distribution tree.
    for name in a.tex_option:
        import subprocess
        if not re.fullmatch(r'[A-Za-z0-9_-]+\.clo',name): raise SystemExit('Invalid option')
        def kp(arg):
            return Path(subprocess.check_output(['kpsewhich',arg],text=True).strip()).resolve()
        opt=kp(name)
        if not opt.is_file() or not opt.is_relative_to(kp('-var-value=TEXMFDIST')): raise SystemExit('Unverified option')
        print('system option',opt)
        issues=[x for x in issues if not x.startswith('missing or outside scope: '+name+' in ')]
        files.append(opt)
    scope=hashlib.sha256((mode+digest(__file__)+digest(Path(__file__).with_name('book_project.py'))+''.join(str(f)+digest(f) for f in files)).encode()).hexdigest()
    rows=[]
    for p in files:
        if p.suffix.lower() not in ('.tex','.ltx'): continue
        name=p.relative_to(a.entry.resolve().parent).as_posix()
        t=p.read_text('utf-8')
        stop=re.search(r'\\(?:endinput\b|end\s*\{document\})',active(t))
        if stop: t=t[:stop.start()]
        def add(i,j,k):
            rows.append([name,str(t.count('\n',0,i)+1),str(i),k,t[i:j],re.sub(r'\s+',' ',t[max(0,i-55):j+55]) if j else '',sha,scope])
        sha=digest(p)
        add(0,0,'file-review')
        for i,j,k in sorted(hits(t)): add(i,j,k)
    print(mode,len(rows),'rows',issues)
    if not rows or (issues and a.check): raise SystemExit('Resolve input coverage first')
    fields=['source','line','offset','kind','text','context','sha256','scope','decision','evidence']
    if a.out:
        with a.out.open('x',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(fields);w.writerows(r+['',''] for r in rows)
        if issues: raise SystemExit('Partial inventory only: resolve input coverage')
    else:
        with a.check.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f)
            if next(reader,None)!=fields: raise SystemExit('Wrong header')
            old=list(reader)
        if [r[:8] for r in old]!=rows: raise SystemExit('Stale or missing rows')
        for n,r in enumerate(old,2):
            allowed=['reviewed'] if r[3]=='file-review' else ['external','nonref','verified-link','source-ambiguity']
            if len(r)!=10 or r[8] not in allowed or not r[9].strip(): raise SystemExit(f'Unresolved row {n}')
if __name__=='__main__': main()


