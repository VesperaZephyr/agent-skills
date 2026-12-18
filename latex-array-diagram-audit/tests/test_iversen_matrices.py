
import sys
from pathlib import Path
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from check_matrix_shapes import scan
from check_matrix_fences import inspect
import pymupdf as f

if __name__ == "__main__":
    root=Path(sys.argv[1])
    p=root/'chapters/ch01.tex'
    rows=scan([p])
    assert {r['line'] for r in rows if 'mismatch' in r}>={1047,1390}
    d=f.open(next(root.glob('(*Iversen*.pdf')))
    assert len(d)==357
    hits={n:inspect(d[n-1])['flags'] for n in (32,38,39)}
    assert any(x[0]=='cross-boundary' and x[2]=='C' for x in hits[32])
    assert all(any(x[0]=='fence-overlap' for x in hits[n]) for n in (38,39))
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        q=Path(tmp)/'fixture.tex'
        q.write_text(p.read_text('utf8').replace(r'\ivmK \begin{pmatrix}',r'\ivmJ \begin{pmatrix}'),encoding='utf8')
        assert not any(r['line']==1390 and 'mismatch' in r for r in scan([q]))
    print('PASS: Iversen 357-page baseline; three overlap regions and two dimension conflicts; corrected product passes')
