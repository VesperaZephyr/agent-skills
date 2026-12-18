"""Run against the unmodified Iversen source directory."""
import sys
from pathlib import Path
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from audit_xref_coverage import hits

if __name__ == "__main__":
    for ch,line,b in [('02',480,'2.2.iii'),('02',919,'2.2.i'),('02',1323,'6.9.ii'),('03',1471,'II 6.11'),('07',542,'II.2.2.i'),('09',184,'II.11.11'),('11',814,'3.4')]:
        t=(Path(sys.argv[1])/'chapters'/('ch'+ch+'.tex')).read_text('utf8')
        lines=t.splitlines(True)
        i=sum(map(len,lines[:line-1]))+lines[line-1].index(b)
        assert any(l==i and h==i+len(b) for l,h,k in hits(t)),(ch,line,b)
    for s in [r'\hyperref[lem:II.2.2]{II.2.2.i}',r'\hyperlink{foo}{II 6.11}']:
        assert not list(hits(s))
    print('PASS: 7 full spans and 2 already linked controls')
