"""Behavioral checks with disposable PDFs; no book source mutation."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import pymupdf

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


freeze = load('freeze_review_pdf')
compare = load('compare_pdf_pages')
lattice = load('generate_clipped_lattice')
collisions = load('check_label_collisions')
inventory = load('inventory_diagrams')
scanner = load('scan_diagram_defect_families')


def pdf(path, texts):
    with pymupdf.open() as doc:
        for text in texts:
            page = doc.new_page(width=200, height=200)
            page.insert_text((25, 50), text)
        doc.save(path)


class ToolsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.before, self.after = self.root / 'before.pdf', self.root / 'after.pdf'
        pdf(self.before, ['alpha', 'beta'])
        pdf(self.after, ['alpha', 'changed'])

    def tearDown(self):
        self.temp.cleanup()

    def test_frozen_bytes_and_no_overwrite(self):
        result = freeze.freeze(self.before, self.root / 'frozen')
        self.assertEqual(Path(result['frozen_pdf']).read_bytes(), self.before.read_bytes())
        self.assertEqual(result['pages'], 2)
        with self.assertRaises(FileExistsError):
            freeze.freeze(self.before, self.root / 'frozen')
        with self.assertRaises(ValueError):
            freeze.freeze(self.before, self.root / 'wrong', expected='0' * 64)
        self.assertFalse((self.root / 'wrong').exists())

    def test_mid_copy_mutation_invalidates_bundle(self):
        original_copy = freeze.shutil.copyfile

        def mutating_copy(source, target):
            original_copy(source, target)
            source.write_bytes(source.read_bytes() + b'\n% changed')

        with patch.object(freeze.shutil, 'copyfile', side_effect=mutating_copy):
            with self.assertRaises(ValueError):
                freeze.freeze(self.before, self.root / 'bad')
        self.assertTrue((self.root / 'bad' / 'INVALID.json').exists())
        self.assertFalse((self.root / 'bad' / 'snapshot.json').exists())

    def test_changed_only_and_explicit_mapping(self):
        report = compare.compare(self.before, self.after, None, self.root / 'cmp', save='changed')
        self.assertEqual(report['identical'], 1)
        self.assertEqual(len(list((self.root / 'cmp').glob('*.png'))), 2)
        self.assertEqual(report['pages'][0]['visual_review'], 'not_performed')
        self.assertIsNone(report['pages'][0]['before']['image'])
        inserted = self.root / 'inserted.pdf'
        pdf(inserted, ['new page', 'alpha', 'beta'])
        with self.assertRaises(ValueError):
            compare.compare(self.before, inserted, None, self.root / 'unequal')
        mapped = compare.compare(self.before, inserted, [(1, 2), (2, 3)], self.root / 'mapped', save='none')
        self.assertEqual(mapped['identical'], 2)
        self.assertEqual(mapped['unmapped_after'], [1])
        self.assertFalse(list((self.root / 'mapped').glob('*.png')))

    def test_rejects_duplicate_stale_and_incomplete_maps(self):
        for pairs in [[(1, 1), (1, 2)], [(1, 1), (2, 1)], [(0, 1)]]:
            with self.assertRaises(ValueError):
                compare.compare(self.before, self.after, pairs, self.root / 'reject')
        with self.assertRaises(ValueError):
            compare.compare(self.before, self.after, [(1, 1)], self.root / 'partial', require_complete=True)
        with self.assertRaises(ValueError):
            compare.compare(self.before, self.after, None, self.root / 'stale', expected=('0' * 64, '0' * 64))
        self.assertEqual(compare.parse_pairs('1:2,3-5:4-6'), [(1, 2), (3, 4), (4, 5), (5, 6)])
        with self.assertRaises(ValueError):
            compare.parse_pairs('1-3:2-3')

    def test_comparison_detects_mid_render_mutation(self):
        real_sha = compare.sha
        calls = 0

        def changing_sha(path):
            nonlocal calls
            calls += 1
            return real_sha(path) if calls <= 2 else 'f' * 64

        with patch.object(compare, 'sha', side_effect=changing_sha):
            with self.assertRaises(ValueError):
                compare.compare(self.before, self.after, None, self.root / 'race', save='none')
        self.assertTrue((self.root / 'race' / 'INVALID.json').exists())
        self.assertFalse((self.root / 'race' / 'comparison.json').exists())

    def test_cli_hash_bound_pairs_file(self):
        mapping = self.root / 'map.json'
        mapping.write_text(json.dumps(dict(before_sha256=compare.sha(self.before),
                                          after_sha256=compare.sha(self.after),
                                          pairs=[dict(before=1, after=1)])), encoding='utf-8')
        result = subprocess.run([sys.executable, str(SCRIPTS / 'compare_pdf_pages.py'),
                                 str(self.before), str(self.after), '--pairs-file', str(mapping),
                                 '--save', 'none', '--out', str(self.root / 'cli')], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['unmapped_before_count'], 1)
        saved = json.loads((self.root / 'cli' / 'comparison.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['unmapped_before'], [2])
        self.assertEqual(json.loads(result.stdout)['visual_review'], 'not_performed')

    def test_non_node_boundary_intersection(self):
        self.assertEqual(lattice.clipped_segment(-1, 1, 3, 2, 6, -5), (.5, 1.0))
        self.assertIsNone(lattice.clipped_segment(-3, 0, 3, 2, 6, -5))
        for dx, dy in [(1, 0), (2, 1), (3, 2)]:
            output = lattice.generate(dx=dx, dy=dy)
            self.assertEqual(output.count('\\fill '), 42)
        with self.assertRaises(ValueError):
            lattice.generate(dx=0)

    def test_label_collision_z_order(self):
        # 1) Unmasked stroke crossing word -> REAL [stroke]
        p_stroke = self.root / 'col_stroke.pdf'
        with pymupdf.open() as doc:
            pg = doc.new_page(width=200, height=200)
            pg.draw_line((20, 47), (120, 47), color=(0, 0, 0), width=1)
            pg.insert_text((40, 50), 'P1', fontsize=10)
            doc.save(p_stroke)
        real, masked = collisions.check_pages(str(p_stroke), [1])
        self.assertEqual(len(real), 1)
        self.assertEqual(real[0]['reason'], 'stroke')
        self.assertEqual(masked, [])

        # 2) Stroke -> white halo -> text -> MASKED
        p_masked = self.root / 'col_masked.pdf'
        with pymupdf.open() as doc:
            pg = doc.new_page(width=200, height=200)
            pg.draw_line((20, 47), (120, 47), color=(0, 0, 0), width=1)
            pg.draw_rect(pymupdf.Rect(35, 38, 65, 56), color=None, fill=(1, 1, 1))
            pg.insert_text((40, 50), 'P1', fontsize=10)
            doc.save(p_masked)
        real, masked = collisions.check_pages(str(p_masked), [1])
        self.assertEqual(real, [])
        self.assertEqual(len(masked), 1)

        # 3) White halo -> text -> stroke painted after -> REAL [drawn_over_halo]
        p_over = self.root / 'col_over_halo.pdf'
        with pymupdf.open() as doc:
            pg = doc.new_page(width=200, height=200)
            pg.draw_rect(pymupdf.Rect(35, 38, 65, 56), color=None, fill=(1, 1, 1))
            pg.insert_text((40, 50), '0', fontsize=10)
            pg.draw_line((20, 47), (120, 47), color=(0, 0, 0), width=1)
            doc.save(p_over)
        real, masked = collisions.check_pages(str(p_over), [1])
        self.assertEqual(len(real), 1)
        self.assertEqual(real[0]['reason'], 'drawn_over_halo')
        self.assertEqual(masked, [])

        # 4) Text -> white fill painted after -> REAL [occluded_by_fill]
        p_fill = self.root / 'col_fill.pdf'
        with pymupdf.open() as doc:
            pg = doc.new_page(width=200, height=200)
            pg.insert_text((40, 50), 'P2', fontsize=10)
            pg.draw_rect(pymupdf.Rect(35, 38, 65, 56), color=None, fill=(1, 1, 1))
            doc.save(p_fill)
        real, masked = collisions.check_pages(str(p_fill), [1])
        self.assertEqual(len(real), 1)
        self.assertEqual(real[0]['reason'], 'occluded_by_fill')
        self.assertEqual(masked, [])

    def test_text_overlap_and_multiline_span_split(self):
        # Genuine overlapping independent text draws -> REAL [text_overlap]
        p_ov = self.root / 'ov.pdf'
        with pymupdf.open() as doc:
            pg = doc.new_page(width=200, height=200)
            pg.insert_text((40, 50), 'AB', fontsize=10)
            pg.insert_text((42, 50), 'CD', fontsize=10)
            doc.save(p_ov)
        real, _ = collisions.check_pages(str(p_ov), [1], bbox_mode='glyph', check_text_overlap=True)
        self.assertTrue(any(x['reason'] == 'text_overlap' for x in real))

        # Simulated XeLaTeX wrapped span: line 1 ends right, line 2 starts left
        chars = [
            (ord('A'), 0, (0, 0), (380.0, 100.0, 390.0, 110.0)),
            (ord('B'), 0, (0, 0), (390.0, 100.0, 400.0, 110.0)),
            (ord('C'), 0, (0, 0), (50.0, 115.0, 60.0, 125.0)),
            (ord('D'), 0, (0, 0), (60.0, 115.0, 70.0, 125.0)),
        ]
        clusters = collisions._split_span_clusters(chars, seq=7)
        self.assertEqual([c['text'] for c in clusters], ['AB', 'CD'])
        # Inner word between lines must not overlap either split cluster
        items = clusters + [{'bbox': (120.0, 115.0, 150.0, 125.0), 'text': '3.2/3', 'seq': (8, 8)}]
        self.assertEqual(collisions.find_text_overlaps(items, pno=1), [])

    def test_inventory_heuristic_and_defect_scanner_f1_f6(self):
        self.assertEqual(
            inventory.classify_heuristic('array', r'\begin{array}{c} A \to B \\ \downarrow \\ C \end{array}'),
            ('likely_flattened_array_diagram', True),
        )
        self.assertEqual(
            inventory.classify_heuristic('pmatrix', r'\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}'),
            ('likely_ordinary_matrix_or_chain', False),
        )
        self.assertEqual(
            inventory.classify_heuristic('tikzcd', r'\begin{tikzcd} A \arrow[r] & B \end{tikzcd}'),
            ('explicit_diagram_env', False),
        )

        # Comments ignored; nested [] option allowed; \arrow[...] supported; F1-F6 covered
        tex = [
            r'\begin{tikzcd}[row sep=large, column sep={3em,between origins}]',
            r'% \arrow[l, "ignored"]',
            r'A \arrow[l, "f"] \arrow[d, "g"] \arrow[r, "a,b"] \arrow[r] \arrow[r] & B \\',
            r'C \arrow[dl] \arrow[dr] & D \\',
            r'\arrow[from=1-1, to=2-2, crossing over]',
            r'\arrow[from=1-2, to=2-1, crossing over]',
            r'\arrow[from=2-1, to=1-2, crossing over]',
            r'\end{tikzcd}',
            r'\arrow[l, "outside-env-ignored"]',
        ]
        hits = scanner.scan_lines(tex)
        self.assertEqual(len(hits['F1']), 1)
        self.assertEqual(len(hits['F2']), 1)
        self.assertEqual(len(hits['F3']), 1)
        self.assertEqual(len(hits['F4']), 1)
        self.assertEqual(len(hits['F5']), 1)
        # All 3 crossing over edges sit strictly after the base matrix -> NO F6 false positive
        self.assertEqual(hits['F6'], [])

        # Crossing over placed in the middle (or missing from=) must fire F6
        tex_bad = [
            r'\begin{tikzcd}',
            r'A \arrow[r, crossing over] & B \\',
            r'C \arrow[r] & D',
            r'\end{tikzcd}',
        ]
        self.assertEqual(len(scanner.scan_lines(tex_bad)['F6']), 1)

    def test_diagram_regression_fixes(self):
        # F3 must NOT fire on a single dl or ul arrow
        self.assertEqual(scanner.scan_lines([r'\begin{tikzcd}', r'A \ar[dl]', r'\end{tikzcd}'])['F3'], [])
        self.assertEqual(scanner.scan_lines([r'\begin{tikzcd}', r'A \ar[ul]', r'\end{tikzcd}'])['F3'], [])
        # F2 must NOT be bypassed by "equal" inside a quoted label
        self.assertEqual(len(scanner.scan_lines([r'\begin{tikzcd}', r'A \arrow[d, "\text{equal}"] \\ B', r'\end{tikzcd}'])['F2']), 1)
        # Nested braces & multiline arrows must still be parsed
        self.assertEqual(len(scanner.scan_lines([r'\begin{tikzcd}', r'A \arrow[l, {shift left={2pt}}] & B', r'\end{tikzcd}'])['F1']), 1)
        self.assertEqual(len(scanner.scan_lines([r'\begin{tikzcd}', r'A \arrow[l,', r'"f"]', r'\end{tikzcd}'])['F1']), 1)
        # Duplicate identical shift left must trigger F5
        self.assertEqual(len(scanner.scan_lines([r'\begin{tikzcd}', r'A \arrow[r, shift left] \arrow[r, shift left] & B', r'\end{tikzcd}'])['F5']), 1)
        # Trailing phantom corner mark must NOT trigger F6 on preceding crossing over
        self.assertEqual(scanner.scan_lines([
            r'\begin{tikzcd}',
            r'A & B \\ C & D \arrow[from=1-1, to=2-2, crossing over] \arrow[from=1-1, to=2-2, phantom]',
            r'\end{tikzcd}',
        ])['F6'], [])
        # Back-to-back tikzcd on one line
        self.assertEqual(len(scanner.scan_lines([
            r'\begin{tikzcd} A \arrow[r] & B \end{tikzcd} outside \arrow[l] \begin{tikzcd} C \arrow[l] & D \end{tikzcd}'
        ])['F1']), 1)

        # Inventory: non-bare single-column arrays and matrix/gathered diagrams
        self.assertEqual(inventory.classify_heuristic('array', r'\begin{array}[t]{c} A \to B \\ \downarrow \\ C \end{array}'), ('likely_flattened_array_diagram', True))
        self.assertEqual(inventory.classify_heuristic('array', r'\begin{array}{|c|} A \to B \\ \downarrow \\ C \end{array}'), ('likely_flattened_array_diagram', True))
        self.assertEqual(inventory.classify_heuristic('matrix', r'\begin{matrix} A & \to & B \\ \downarrow & & \downarrow \\ C & \to & D \end{matrix}'), ('likely_flattened_array_diagram', False))

        # Collisions: minus sign kept; closePath=False white circle detected; full-page white rect ignored
        self.assertFalse(collisions._is_thin_rule_bbox((10, 10, 16, 10.6)))
        self.assertTrue(collisions._is_thin_rule_bbox((10, 10, 30, 10.4)))
        p_circ = self.root / 'col_circle_halo.pdf'
        with pymupdf.open() as doc:
            pg = doc.new_page(width=200, height=200)
            pg.draw_rect(pg.rect, color=None, fill=(1, 1, 1))  # full-page background
            pg.draw_line((20, 100), (180, 100), color=(0, 0, 0), width=1)
            pg.draw_circle((100, 100), 18, fill=(1, 1, 1), color=None)
            pg.insert_text((94, 103), 'f', fontsize=10)
            doc.save(p_circ)
        real, masked = collisions.check_pages(str(p_circ), [1])
        self.assertEqual(real, [])
        self.assertEqual(len(masked), 1)


if __name__ == '__main__':
    unittest.main()
