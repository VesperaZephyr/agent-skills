import json
from pathlib import Path
import tempfile
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import figure_fidelity_audit as f

class Facts(unittest.TestCase):
    def test_trapezoid_triangle(self):
        self.assertIn("mismatch: vertices",f.compare_facts({"vertices":4,"shape":"trapezoid"},{"vertices":3,"shape":"triangle"}))
    def test_series_parallel_and_scale(self):
        errs=f.compare_facts({"edges":[["A","B"],["B","C"]],"scale":"10 kPa"},{"edges":[["A","C"],["A","C"]],"scale":"100 kPa"})
        self.assertEqual(errs,["mismatch: edges","mismatch: scale"])
    def test_direction_option(self):
        self.assertEqual(f.compare_facts({"arrows":[["u","v"]],"panel":"B"},{"arrows":[["v","u"]],"panel":"C"}),["mismatch: arrows","mismatch: panel"])
    def test_unresolved(self):
        self.assertEqual(f.compare_facts({"phase":None},{"phase":None}),["unresolved fact: phase"])
    def test_equal(self):
        self.assertEqual(f.compare_facts({"label":"t/s","vertices":4},{"vertices":4,"label":"t/s"}),[])
    def test_manifest_stale(self):
        try:
            import fitz
            from PIL import Image
        except ImportError: self.skipTest("requires PyMuPDF/Pillow")
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for name in ("source","target"):
                doc=fitz.open();p=doc.new_page(width=100,height=100)
                p.draw_rect(fitz.Rect(20,20,80,60));doc.save(root/(name+".pdf"));doc.close()
            r={"id":"A","mode":"redraw","source_ref":"example 5-15",
               "source":{"pdf":"source.pdf","page":1,"clip":[10,10,90,90]},
               "target":{"pdf":"target.pdf","page":1,"clip":[10,10,90,90]},
               "expected":{"vertices":4},"observed":{"vertices":4}}
            ledger=root/"ledger.json"
            ledger.write_text(json.dumps({"inventory":["A"],"figures":[r]}))
            prepared=f.run(ledger,root/"prep","prepare")
            self.assertFalse(prepared["errors"])
            hashes=prepared["figures"][0]["sha256"]
            r["review"]={**{k+"_sha256":v for k,v in hashes.items()},
                         "semantic":"pass","layout":"pass","solution":"pass","notes":"reviewed"}
            ledger.write_text(json.dumps({"inventory":["A"],"figures":[r]}))
            self.assertFalse(f.run(ledger,root/"check")["errors"])
            r["review"]["target_sha256"]="stale";r["observed"]["vertices"]=3
            ledger.write_text(json.dumps({"inventory":["A","B"],"figures":[r]}))
            errors=f.run(ledger,root/"bad")["errors"]
            for term in ("stale","mismatch","missing or repeated: B"):
                self.assertTrue(any(term in x for x in errors))

if __name__=="__main__": unittest.main()
