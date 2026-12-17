"""Small independent fixtures. Run unittest discovery with PyMuPDF installed."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_diagram_panels import inspect as inspect_panel, named_edges, pymupdf
from check_label_collisions import flatten, seg_rect_hit
from check_matrix_shapes import scan


class DiagramTests(unittest.TestCase):
    def test_missing_arrow_with_label(self):
        panel = r'\node at (1,1) {$fd$}; \draw[->] (B) -- (D);'
        self.assertEqual(named_edges(panel), {('B', 'D')})
        self.assertIn(('D', 'B'), named_edges(panel + r'\draw[->] (D) -- node[left] {$fd$} (B);'))

    def test_strands_and_duplicate_words(self):
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((15, 20), 'qg')
            spec = dict(id='panel', rect=[0, 0, 100, 100], cuts=[[50, 2]], words=['qg'])
            page.draw_line((10, 40), (90, 40))
            self.assertFalse(inspect_panel(page, spec)['ok'])
            page.draw_bezier((10, 60), (30, 80), (60, 80), (90, 60))
            self.assertTrue(inspect_panel(page, spec)['ok'])
            spec['words'].append('qg')
            self.assertEqual(inspect_panel(page, spec)['missing'], ['qg'])

    def test_arc_and_chord(self):
        segments = list(flatten((0, 0), (0, 10), (10, 10), (10, 0)))
        self.assertFalse(any(seg_rect_hit(a, b, (4, -1, 6, 1)) for a,b in segments))
        self.assertTrue(any(seg_rect_hit(a, b, (4, 7, 6, 8)) for a,b in segments))

    def test_matrix_product(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'matrix.tex'
            column = r'\begin{pmatrix}a\\b\end{pmatrix}'
            p.write_text(column * 2, encoding='utf8')
            self.assertIn('mismatch', scan([p])[-1])
            p.write_text(column + column.replace(r'\\', '&'), encoding='utf8')
            self.assertNotIn('mismatch', scan([p])[-1])
