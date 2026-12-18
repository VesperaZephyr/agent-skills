import sys
import tempfile
import subprocess
import unittest
from pathlib import Path
import pymupdf


class EquationTools(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def tool(self, name, *args, code=0):
        path = Path(__file__).resolve().parents[1] / 'scripts' / (name+'.py')
        p = subprocess.run([sys.executable, '-B', str(path), *args], cwd=self.root,
                           capture_output=True, encoding='utf8', errors='replace')
        self.assertEqual(p.returncode, code, p.stdout+p.stderr)
        return p.stdout

    def test_simulation(self):
        (self.root/'main.tex').write_text(r'\input{ch}')
        (self.root/'ch.tex').write_text(r'\begin{equation}a=b\label{eq:x}\end{equation}')
        aux = self.root/'main.aux'
        aux.write_text(r'\newlabel{eq:x}{{{1}}{1}}')
        self.assertIn('mismatches: 0', self.tool('simulate_eq_numbers','--check-aux'))
        aux.write_text(r'\newlabel{eq:x}{{2}{1}}')
        self.assertIn('mismatches: 1', self.tool('simulate_eq_numbers','--check-aux',code=1))
        aux.write_text('')
        self.assertIn('<missing>', self.tool('simulate_eq_numbers','--check-aux',code=1))

    def test_pdf_lookup_and_band(self):
        with pymupdf.open() as d:
            page = d.new_page()
            page.insert_text((50,80),'Unitary Operators')
            page.insert_text((420,80),'(12)')
            d.save(self.root/'main.pdf')
        self.assertIn('idx=0', self.tool('find_page','ours','Unitary Operators'))
        self.assertIn('(12)', self.tool('dump_tags','ours','1','1','--xmin','350'))
        self.tool('dump_tags','ours','1','2','--xmin','350',code=2)
