import importlib.util
from pathlib import Path
import tempfile
import unittest

try:
    import pymupdf
except ImportError:
    pymupdf = None

ROOT = Path(__file__).resolve().parents[1]


class SourceStyleTests(unittest.TestCase):
    def test_numbered_bookmarks(self):
        for path in ("assets/source-style/sourcebook.cls", "assets/template-v3.3/mathtranslation.cls",
                     "assets/mathtranslations-translation-template.tex"):
            self.assertIn("bookmarksnumbered=true", (ROOT / path).read_text("utf8"))

    def test_route(self):
        for name in ("SKILL.md", "references/workflow.md", "references/review-checklist.md"):
            self.assertIn("source-style.md", (ROOT / name).read_text("utf8"))
        for name in ("main.tex", "sourcebook.cls"):
            self.assertTrue((ROOT / "assets/source-style" / name).is_file())

    @unittest.skipUnless(pymupdf, "PyMuPDF required")
    def test_sample(self):
        spec = importlib.util.spec_from_file_location("sample_book_style", ROOT / "scripts/sample_book_style.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            pdf, out = Path(tmp) / "source.pdf", Path(tmp) / "proof"
            with pymupdf.open() as doc:
                doc.new_page(width=360, height=540).insert_text((40, 50), "First line\nSecond line")
                doc.new_page()
                doc.new_page().set_rotation(90)
                doc.save(pdf)
            with self.assertRaises(ValueError):
                mod.sample(pdf, [0], out)
            rows = mod.sample(pdf, [1, 2, 3, 1], out)["pages"]
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["mm"], [127, 190.5])
            self.assertTrue(rows[0]["fonts"])
            self.assertIsNone(rows[1]["leading_bp"])
            self.assertIn("manual", rows[1]["status"])
            self.assertEqual(rows[2]["rotation"], 90)
            self.assertTrue(all((out / row["preview"]).is_file() for row in rows))
            with self.assertRaises(FileExistsError):
                mod.sample(pdf, [1], out)
