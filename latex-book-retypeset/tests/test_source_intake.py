import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('intake', Path(__file__).parents[1]/'scripts/source_intake.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class Intake(unittest.TestCase):
    def test_shapes(self):
        blocks = list(s.rows('mineru', 1, [
            dict(type='equation', content=r'\begin{array}a\rightarrow b\end{array}'),
            dict(type='equation', content=r'\begin{array}1&2\end{array}'),
            dict(type='image', content=[dict(image_path='a.jpg')]),
            dict(type='text', content='Subject Index')]))
        self.assertIn('diagram-check',blocks[0]['flags'])
        self.assertNotIn('diagram-check',blocks[1]['flags'])
        self.assertEqual(blocks[2]['asset'],'a.jpg')
        self.assertIn('index-heading',blocks[3]['flags'])

    def test_symbol(self):
        a = list(s.rows('mineru', 1, [dict(type='equation',content='a<b')]))
        b = list(s.rows('paddle', 1, dict(parsing_res_list=[dict(block_label='display_formula',block_content='a>b')])))
        self.assertEqual(next(s.differences(a+b))['mineru']['text'],'<')

    def test_alignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'x.json'
            for bad in [dict(pages=[dict(page_idx=0)]*2), [dict(prunedResult={})], {}]:
                s.dump(p,bad)
                with self.assertRaises(ValueError):
                    s.load_ocr(p,2)

    def test_book(self):
        import pymupdf
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as log:
            d = Path(tmp)
            pdf,m,p = d/'b.pdf',d/'m.json',d/'p.json'
            with pymupdf.open() as f:
                f.new_page().insert_text((40,40),'following diagram')
                f.new_page().set_rotation(90)
                f.save(pdf)
            s.dump(m,dict(pages=[dict(page_idx=i,blocks=[]) for i in (1,0)]))
            s.dump(p,[dict(prunedResult=dict(parsing_res_list=[]))]*2)
            for i,inputs in enumerate([[],[m],[p],[p,m]]):
                out = d/str(i)
                s.build(pdf,inputs,out)
                self.assertEqual((out/'1.diff.json').exists(),i==3)
                self.assertIn('diagram-cue',s.read(out/'1.json')[0]['flags'])
            with self.assertRaises(ValueError):
                s.build(pdf,[m,m],d/'dup')
            with self.assertRaises(FileExistsError):
                s.build(pdf,[],out)
            s.context(d/'0',2,1,True,False,0)
            self.assertIn('following diagram',log.getvalue())
            pdf.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                s.context(out,1,0,True,False,0)
