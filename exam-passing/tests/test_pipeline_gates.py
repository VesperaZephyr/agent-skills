import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
SCRIPTS=Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0,str(SCRIPTS))
from lecture_notes_audit import Auditor
from figure_fidelity_audit import run, verified_crop_assets

class Gates(unittest.TestCase):
    def test_exact_raster_asset(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);tex=root/"notes.tex"
            tex.write_text(r"\documentclass{article}"+"\n"+r"\begin{document}"+"\n"+
                r"\includegraphics{approved.png}\includegraphics{other.png}"+"\n"+r"\end{document}",encoding="utf8")
            issues,_=Auditor(tex,eol_mode="any",verified_assets={str((root/"approved.png").resolve())}).run()
            self.assertEqual(sum(i.code=="verified-source-crop" for i in issues),1)
            self.assertEqual(sum(i.code=="raster-graphic" for i in issues),1)

    def test_crop_digest_gate(self):
        try:
            import pymupdf as fitz
            from PIL import Image
        except ImportError: self.skipTest("PDF/Pillow missing")
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for name in ("source","target"):
                doc=fitz.open();p=doc.new_page(width=100,height=100)
                p.draw_rect(fitz.Rect(20,20,80,60));doc.save(root/(name+".pdf"));doc.close()
            with fitz.open(root/"source.pdf") as doc: doc[0].get_pixmap().save(root/"crop.png")
            r={"id":"A","mode":"original_crop","source_ref":"source p1","fallback_reason":"complex apparatus",
               "asset":"crop.png","asset_sha256":hashlib.sha256((root/"crop.png").read_bytes()).hexdigest(),
               "source":{"pdf":"source.pdf","page":1,"clip":[10,10,90,90]},
               "target":{"pdf":"target.pdf","page":1,"clip":[10,10,90,90]},
               "expected":{"vertices":4},"observed":{"vertices":4}}
            ledger=root/"ledger.json";ledger.write_text(json.dumps({"inventory":["A"],"figures":[r]}))
            hashes=run(ledger,root/"prepare","prepare")["figures"][0]["sha256"]
            r["review"]={"source_sha256":hashes["source"],"target_sha256":hashes["target"],"semantic":"pass","layout":"pass","solution":"pass","notes":"reviewed"}
            ledger.write_text(json.dumps({"inventory":["A"],"figures":[r]}))
            self.assertEqual(verified_crop_assets(ledger),{str((root/"crop.png").resolve())})
            (root/"crop.png").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"stale"): verified_crop_assets(ledger)

    @unittest.skipUnless(shutil.which("xelatex") and shutil.which("pdftotext"),"TeX/Poppler not installed")
    def test_build_relative_input_and_failed_copyback(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"chapters").mkdir()
            tex=root/"notes.tex"; (root/"chapters"/"piece.tex").write_text("Verified source text.",encoding="utf8")
            tex.write_text(r"\documentclass{article}\begin{document}\input{chapters/piece.tex}\end{document}",encoding="utf8")
            report=root/"build.json"
            cmd=[sys.executable,"-B",str(SCRIPTS/"lecture_notes_build.py"),str(tex),"--passes","2","--strict","--copy-back","--json",str(report)]
            proc=subprocess.run(cmd,cwd=root,capture_output=True,timeout=120)
            self.assertEqual(proc.returncode,0,proc.stdout.decode("utf8","replace"))
            first=json.loads(report.read_text(encoding="utf8")); before=tex.with_suffix(".pdf").read_bytes()
            tex.write_text(r"\documentclass{article}\begin{document}\thiscommanddoesnotexist\end{document}",encoding="utf8")
            proc=subprocess.run(cmd,cwd=root,capture_output=True,timeout=120)
            self.assertNotEqual(proc.returncode,0)
            self.assertEqual(before,tex.with_suffix(".pdf").read_bytes())
            second=json.loads(report.read_text(encoding="utf8"))
            self.assertNotEqual(first["workdir"],second["workdir"])
            self.assertIsNone(second["copied_back"])

if __name__=="__main__": unittest.main()
