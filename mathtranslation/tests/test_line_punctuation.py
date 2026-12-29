import importlib.util
import tempfile
import unittest
from pathlib import Path
import pymupdf

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_line_punctuation.py"
SPEC = importlib.util.spec_from_file_location("audit_line_punctuation", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class LinePunctuationTests(unittest.TestCase):
    def test_detects_bol_and_eol_and_merges_same_baseline_spans(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "sample.pdf"
            with pymupdf.open() as doc:
                pg = doc.new_page(width=420, height=600)
                # 1) Genuine line-initial comma at left margin
                pg.insert_text((50, 100), ", then we have", fontsize=10)
                # 2) Split spans on the SAME baseline (small gap) -> NOT a line-initial violation
                pg.insert_text((50, 130), "x", fontsize=10)
                pg.insert_text((58, 130), ", y = 0", fontsize=10)
                # 3) TOC dot leader -> ignored
                pg.insert_text((50, 160), ". . . . . . 12", fontsize=10)
                # 4) Decimal number -> ignored
                pg.insert_text((50, 190), ".5", fontsize=10)
                # 5) Genuine line-final opening bracket near right margin
                pg.insert_text((280, 220), "see lemma (", fontsize=10)
                # 6) Two-column layout: right column starts with closing paren after >28pt gap
                pg.insert_text((50, 260), "left col", fontsize=10)
                pg.insert_text((240, 260), ") right col", fontsize=10)
                doc.save(pdf)

            rep = MOD.audit_pdf(pdf)
            kinds_chars = [(c["kind"], c["char"], round(c["baseline"])) for c in rep["candidates"]]
            self.assertIn(("bol", ",", 100), kinds_chars)
            self.assertIn(("eol", "(", 220), kinds_chars)
            # Split-span comma at y=130 must NOT be flagged
            self.assertFalse(any(b == 130 for _, _, b in kinds_chars))
            # TOC leader and decimal must NOT be flagged
            self.assertFalse(any(b in (160, 190) for _, _, b in kinds_chars))

            # Two-column check: right column at x=240 (not near left 0.28*420=117.6, no CJK) is filtered
            # unless CJK is present; verify multi-column splitting keeps them separate lines
            with pymupdf.open(pdf) as doc:
                vlines, _ = MOD.cluster_visual_lines(doc[0])
            row_260 = [v for v in vlines if abs(v["baseline"] - 260) < 2]
            self.assertEqual(len(row_260), 2)


if __name__ == "__main__":
    unittest.main()
