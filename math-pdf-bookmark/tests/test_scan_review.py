import sys, tempfile, unittest
from pathlib import Path
import pymupdf as f
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import word_layer as wl
import link_review as lr

class ScanTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/"scan.pdf"
        self.out = self.root/"new.pdf"
        self.dump = self.root/"words.txt"
        self.dump.write_text("#dpi=72;scale=1;lang=en-US\n##### page_001.png size=360x600\n44\t232\t294\t10\tneighborhoods\n")
        with f.open() as d:
            p = d.new_page(width=360,height=600)
            pix = f.Pixmap(f.csRGB,f.IRect(0,0,360,600))
            pix.clear_with(255)
            p.insert_image(p.rect,pixmap=pix)
            p.insert_text((153,51),"neighborhoods",fontsize=7,render_mode=3)
            for x,y in [(90,100),(101,345)]:
                p.insert_link({"from":f.Rect(x,330,x+18,342),"page":0,"kind":1,"to":f.Point(0,y)})
            d.save(self.source)

    def test_drift(self):
        wl.rebuild(self.source,self.dump,self.out)
        with f.open(self.out) as d:
            p = d[0]
            self.assertEqual(len(p.get_links()),2)
            self.assertEqual(p.get_textbox(f.Rect(231,43,295,55)),"neighborhoods")
            self.assertFalse(p.get_textbox(f.Rect(150,43,201,55)))
            self.assertAlmostEqual(p.search_for("neighborhoods")[0].x1,294,places=1)

    def test_unsupported(self):
        with f.open(self.source) as d:
            p=d[0]
            p.insert_text((10,70),"visible")
            with self.assertRaises(ValueError):
                wl.image_only(d,p)
        self.dump.write_text(self.dump.read_text().replace("dpi=72","dpi=300"))
        with self.assertRaises(ValueError):
            wl.rebuild(self.source,self.dump,self.out)

    def test_old_prefix(self):
        with f.open(self.source) as d:
            old,correct=list(lr.records(d))
        self.assertTrue(old["flags"])
        plan=dict(sha256=lr.digest(self.source),edits=[dict(old,action="drop",reason="wrong prefix")])
        lr.edit(self.source,plan,self.out)
        with f.open(self.out) as d:
            self.assertEqual([r["to"] for r in lr.records(d)],[correct["to"]])
        plan["sha256"]="stale"
        with self.assertRaises(ValueError):
            lr.edit(self.source,plan,self.root/"stale.pdf")

    def test_new_link(self):
        row=dict(action="add",page=1,target=1,box=[98,128,117,138],to=[0,73],reason="example")
        lr.edit(self.source,dict(sha256=lr.digest(self.source),edits=[row]),self.out)
        with f.open(self.out) as d:
            self.assertEqual(lr.destination(d,list(lr.records(d))[-1]).y,73)

    def test_blank_needs_review(self):
        self.dump.write_text(''.join(self.dump.read_text().splitlines(True)[:2]))
        with self.assertRaises(ValueError):
            wl.rebuild(self.source,self.dump,self.out)
        wl.rebuild(self.source,self.dump,self.out,blank=[1])
        with f.open(self.source) as a, f.open(self.out) as b:
            self.assertEqual(a[0].read_contents(), b[0].read_contents())

    def test_phrase_and_line_boundary(self):
        self.dump.write_text(self.dump.read_text()+'44\t297\t319\t10\tform\n59\t320\t339\t10\tsets\n')
        words=wl.read_words(self.dump)[1][1][2]
        self.assertEqual([t for _,t in wl.spaced(words)],['neighborhoods',' ','form','sets'])
        wl.rebuild(self.source,self.dump,self.out,spaces=True)
        with f.open(self.out) as d:
            self.assertIn('neighborhoods form',d[0].get_text())
