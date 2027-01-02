"""Run directly. Optional --katz and --toroidal point at book roots."""
import sys
from pathlib import Path
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import argparse, csv, collections, subprocess, tempfile
from audit_xref_coverage import hits

def check(t,i,b):
    assert t[i:i+len(b)]==b
    assert any(l<i+len(b) and h>i for l,h,k in hits(t)), (b,t[max(0,i-25):i+len(b)+25])

def regression():
    for b in ['Th. 5','the previous lemma','Step II','(x)','1.11.1.0-2','theorem 3.10.7','Example D','the following\nlemma']:
        check('see '+b,4,b)
    for t in [r'\hyperlink{a}{\emph{Theorem 4}}',r'\hyperref[ka:1]{(3.10.7.1)}',r'\eqref{ka:1.2.3}',r'\chapref{chap:1}',r'\thmref{thm:1.1}',r'\mtparalabel{mtpara:1.6.2}{Schwarz}',r'$f(1)+I$',r'% Theorem 5']:
        assert not list(hits(t)),t
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        entry=root/'main.tex'
        entry.write_text(r'\input{intro}')
        intro=root/'intro.tex'
        intro.write_text('the following lemma')
        out=root/'audit.csv'
        def run(flag,ok):
            proc=subprocess.run([sys.executable,'-B',str(SCRIPTS / 'audit_xref_coverage.py'),str(entry),flag,str(out)],capture_output=True)
            assert (proc.returncode==0)==ok,proc.stderr
        run('--out',True)
        run('--check',False)
        with out.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.reader(f))
        assert len(rows)==4
        for row in rows[1:]:
            row[-2:]=['reviewed' if row[3]=='file-review' else 'external','fixture']
        def save(data):
            with out.open('w',encoding='utf-8-sig',newline='') as f: csv.writer(f).writerows(data)
        save(rows)
        run('--check',True)
        save(rows[1:])
        run('--check',False)
        save(rows)
        intro.write_text('the next lemma')
        run('--check',False)
        entry.write_text(r'\input{missing}')
        run('--check',False)

def katz(root):
    for ch,n,b in [('ch1',679,'1.11.1.0-2'),('ch1',693,'1.11.1.0-2'),('ch3',422,'3.1'),('ch3',608,'part 5'),('ch3',608,'theorem 3.10.7'),('ch3',886,'the following lemma'),('app3',179,'the following lemma'),('app3',213,'previous lemma')]:
        t=(root/'chapters'/(ch+'.tex')).read_text('utf8')
        lines=t.splitlines(True)
        check(t,sum(map(len,lines[:n-1]))+lines[n-1].index(b),b)
    print('Katz: 8 spans')

def toroidal(root):
    seen=collections.Counter()
    with (root/'xref-check.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['Previous destination']: continue
            p=root/'verified'/(r['TeX block']+'.tex')
            b=r['Display text']
            key=r'\hyperlink{'+r['Named destination']+'}{'+b+'}'
            parts=p.read_text('utf8').split(key)
            seen[p,key]+=1
            n=seen[p,key]
            assert n<len(parts)
            x=key.join(parts[:n])
            check(x+b+key.join(parts[n:]),len(x),b)
    assert sum(seen.values())==95
    print('Toroidal: 95 spans')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--katz',type=Path)
    ap.add_argument('--toroidal',type=Path)
    a=ap.parse_args()
    regression()
    if a.katz: katz(a.katz)
    if a.toroidal: toroidal(a.toroidal)
    print('PASS')


import unittest

class CrossReferenceRegression(unittest.TestCase):
    def test_coverage(self):
        regression()
