import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_bare_references import scan
from audit_translation_xrefs import HEADER, inventory, verify


class TranslationReferences(unittest.TestCase):
    def hits(self, text):
        return {r['text'] for r in scan(Path('sample.tex'), text)}

    def test_indirect(self):
        text = r'由上一定理及 II.2.2.i，参见 II 6.11 和 2.2.iii 的第（二）项，见图 3.2。'
        self.assertTrue({'上一定理','II.2.2.i','II 6.11','2.2.iii','图 3.2','第（二）项'} <= self.hits(text))

    def test_partial(self):
        text = r'\hyperref[a]{定理 1.2}、1.3 及（iii），\footnote{由前一引理}。'
        self.assertTrue({'、1.3','（iii）','前一引理'} <= self.hits(text))
        self.assertNotIn('定理 1.2',self.hits(text))

    def test_definition_and_link(self):
        self.assertFalse(self.hits(r'\verb|定理 1| \item[(iii)] $f(X)$ \tag{3.2}\hyperlink{x}{\emph{定理 4}} % (iii)'))
        self.assertIn('(iii)',self.hits(r'\hypertarget{x}{由 (iii) 可得}'))

    def test_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp)/'main.tex'
            entry.write_text(r'\input{body}',encoding='utf8')
            body = Path(tmp)/'body.tex'
            body.write_text(r'由前一引理。\endinput (iii)',encoding='utf8')
            rows = inventory(entry)
            self.assertEqual(len(rows),3)
            def stream(data):
                f = io.StringIO()
                csv.writer(f).writerows([HEADER]+data)
                f.seek(0)
                return f
            with self.assertRaises(ValueError):
                verify(rows,stream([r+['',''] for r in rows]))
            complete = [r+['reviewed' if r[3]=='file-review' else 'external','fixture'] for r in rows]
            verify(rows,stream(complete))
            with self.assertRaises(ValueError):
                verify(rows,stream(complete[1:]))
            body.write_text('由后一引理。',encoding='utf8')
            with self.assertRaises(ValueError):
                verify(inventory(entry),stream(complete))
