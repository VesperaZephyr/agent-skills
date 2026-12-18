"""Shared behavioral contract. Run separately in each standalone skill."""
from pathlib import Path
import sys
import tempfile
import unittest
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import book_project
import book_build
import figure_page_pair_review as pairs
import figure_size_review as sizes
import source_intake


class SharedContract(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_input_lists_literals_wrappers_and_optional(self):
        entry = self.root / 'main.tex'
        entry.write_text(r'\input{a,b}\input{one,two}\InputIfFileExists{absent}{}{}\wrap{title}{c}', encoding='utf8')
        for n in ('a', 'b', 'one,two', 'c'):
            (self.root / (n+'.tex')).touch()
        (self.root/'book-audit.json').write_text('{"inputs":{"wrap":2},"required":["c.tex"]}')
        files, events, issues, mode = book_project.project(entry)
        self.assertEqual([p.stem for p in files], ['main', 'a', 'b', 'one,two', 'c'])
        self.assertFalse(issues)
        self.assertEqual(mode, 'static')
        self.assertTrue(events)

    def test_severe_underfull_and_baseline(self):
        over = r'Overfull \hbox (4pt too wide) at lines 10--12'
        self.assertFalse(book_build.audit_log_text(over, baseline=over)[1])
        self.assertTrue(book_build.audit_log_text(over+'\n'+over, baseline=over)[1])
        self.assertTrue(book_build.audit_log_text(r'Underfull \vbox (badness 10000)', True)[1])
        self.assertIn('10--12', next(book_build.box_report(over)))

    def test_captions(self):
        cap = {'1.1':[dict(page=1)]}
        other = {'1.1':[dict(page=2, id='b')]}
        self.assertEqual(pairs.build_mapping(cap,cap)[0]['status'], 'matched')
        self.assertEqual(pairs.build_mapping(cap,cap,other)[0]['status'], 'caption_placement_disagree')
        self.assertEqual(pairs.build_mapping(cap,{'1.1':cap['1.1']*2})[0]['status'], 'multiple_caption_pages')

    def test_recorder_filter(self):
        fls = self.root/'main.fls'
        (self.root/'current.pdf').touch()
        fls.write_text('INPUT current.pdf\n')
        rows, delta = sizes.recorder_rows([dict(asset='old.pdf',id='a')], self.root/'fig.csv', fls)
        self.assertEqual(delta, dict(removed=['a'],added=['current.pdf']))
        self.assertEqual(rows[0]['asset'],'current.pdf')
        (self.root/'current.pdf').unlink()
        with self.assertRaises(ValueError):
            sizes.recorder_rows(rows, self.root/'fig.csv', fls)

    def test_blank_is_proved(self):
        data = self.root/'pages.json'
        data.write_text('{"pages":[{"page_idx":0}]}')
        with self.assertRaises(ValueError):
            source_intake.load_ocr(data,1)
        with pymupdf.open() as doc:
            page = doc.new_page()
            verified = []
            self.assertEqual(source_intake.load_ocr(data,1,doc,verified), ('mineru',[[]]))
            self.assertEqual(verified,[1])
            page.insert_text((50,50),'a')
            with self.assertRaises(ValueError):
                source_intake.load_ocr(data,1,doc)

    def test_nested_form_measurement_still_supports_legacy_call(self):
        with pymupdf.open() as src, pymupdf.open() as dst:
            page = src.new_page(width=200, height=100)
            page.insert_text((20,40), "diagram")
            target = dst.new_page(width=400, height=400)
            target.show_pdf_page(pymupdf.Rect(40,60,140,110), src, 0)
            old = sizes.rendered_forms(target)
            placements = []
            self.assertEqual(old, sizes.rendered_forms(target, placements))
            self.assertTrue(old)
            self.assertTrue(any(abs(box.width-100)<0.01 and abs(box.height-50)<0.01
                                for _,box in placements))

    def test_utf16_job_and_baseline(self):
        import io, contextlib, codecs
        log = self.root/'main.log'
        base = self.root/'old.log'
        over = r'Overfull \hbox (3pt too wide)'
        base.write_bytes(codecs.BOM_UTF16_BE + (over+'\r\n').encode('utf-16-be'))
        args = [str(self.root), '--audit-only', '--baseline-log', str(base)]
        with contextlib.redirect_stdout(io.StringIO()):
            log.write_bytes(codecs.BOM_UTF16_LE + (over+'\n').encode('utf-16-le'))
            self.assertEqual(book_build.run(args, True), 0)
            log.write_bytes((over+'\n'+r'Underfull \vbox (badness 10000)').encode('utf-16'))
            self.assertEqual(book_build.run(args, True), 1)
            log.write_bytes(codecs.BOM_UTF16_BE + '! fatal'.encode('utf-16-be'))
            self.assertEqual(book_build.run(args, True), 1)

    def test_bibliography_selection(self):
        tex = self.root/'main.tex'
        choose = book_build.bibliography
        self.assertEqual(choose(tex,'auto',None),'none')
        tex.with_suffix('.aux').write_text('% comment\n\\bibdata{refs}\n')
        self.assertEqual(choose(tex,'auto',None),'bibtex')
        bcf = tex.with_suffix('.bcf')
        bcf.touch()
        self.assertEqual(choose(tex,'auto',None),'biber')
        self.assertEqual(choose(tex,'auto',book_build.stamp(bcf)),'bibtex')
        for flag in ('none','bibtex','biber'):
            self.assertEqual(choose(tex,flag,None),flag)

    def test_backend_cli_and_failure(self):
        import io, contextlib
        from unittest.mock import patch
        import subprocess
        (self.root/'main.tex').touch()
        (self.root/'main.aux').write_text(r'\bibdata{references}')
        for flags, expected in [(['--no-biber'],'xelatex'),(['--bib','bibtex'],'bibtex'),
                                (['--bib-backend','biber'],'biber'),([], 'bibtex')]:
            steps = []
            def run(cmd, **kwargs):
                steps.append(Path(cmd[0]).stem)
                return subprocess.CompletedProcess(cmd, int(len(steps)>1), b'', b'')
            with patch.object(book_build.subprocess, 'run', run), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(book_build.run([str(self.root), *flags], True), 1)
            self.assertEqual(steps, ['xelatex',expected])
