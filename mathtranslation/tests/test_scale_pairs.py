from pathlib import Path
import unittest,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import figure_size_review as size
import figure_page_pair_review as pair
from capture_pdf_region import raster_layers
import pymupdf as pdf

class ScaleTests(unittest.TestCase):
    def test_shared_points(self):
        box=pdf.Rect(0,0,100,120)
        a,b=pair.physical_boxes(box,box,pdf.Rect(0,0,500,700),pdf.Rect(0,0,250,350))
        self.assertAlmostEqual(a.width,2*b.width)
    def test_stale(self):
        rows=pair.build_mapping({'2.26':[dict(page=60)]},{'2.26':[dict(page=63)]},
                                {'2.26':[dict(id='fig-2-26',page=68)]})
        self.assertEqual(rows[0]['status'],'caption_placement_disagree')
    def test_with_recorder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'fig-3-16.pdf').touch()
            fls=root/'main.fls'
            fls.write_text(f'PWD {root}\nINPUT ./fig-3-16.pdf\n',encoding='utf8')
            rows,changes=size.recorder_rows([dict(id='fig-3-16-upper',asset='old.pdf')],root/'a.csv',fls)
            self.assertEqual(rows[0]['id'],'fig-3-16')
            self.assertEqual(changes['removed'],['fig-3-16-upper'])
    def test_raster(self):
        with pdf.open() as d:
            page=d.new_page()
            pix=pdf.Pixmap(pdf.csRGB,(0,0,300,150),False)
            pix.clear_with(180)
            page.insert_image((0,0,144,72),pixmap=pix)
            layer=raster_layers(page,pdf.Rect(0,0,72,72))[0]
            self.assertTrue(layer['crosses_clip'])
            self.assertEqual(layer['native_ppi'],[150,150])
    def test_placement(self):
        with pdf.open() as a,pdf.open() as b:
            a.new_page(width=100,height=100).insert_text((20,20),'abc')
            page=b.new_page()
            page.show_pdf_page(pdf.Rect(30,50,230,250),a,0)
            hits=[]
            size.rendered_forms(page,hits)
            self.assertTrue(any(abs(box.x0-30)<.1 and abs(box.width-200)<.1 for _,box in hits))
    def test_lexer_and_raster_recorder(self):
        stream=rb"q (foo \(bar\) /Im1 Do) Tj BI /W 1 /H 1 ID x/F9 Do EI Q 0.5 0 0 0.5 0 0 cm /F1 Do"
        toks=list(size.iter_pdf_tokens(stream))
        self.assertNotIn(b'/Im1',toks)
        self.assertNotIn(b'/F9',toks)
        self.assertIn(b'/F1',toks)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'fig-1.png').touch()
            fls=root/'main.fls'
            fls.write_text(f'PWD {root}\nINPUT ./fig-1.png\n',encoding='utf8')
            rows,_=size.recorder_rows([dict(id='fig-1',asset='fig-1.png')],root/'a.csv',fls)
            self.assertEqual([r['id'] for r in rows],['fig-1'])
