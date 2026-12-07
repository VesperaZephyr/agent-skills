from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).parents[1] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name[:-3], SCRIPTS / name)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CHK = load("check_footnote_text.py")
SURV = load("footnote_survey.py")


class FootnoteFidelityTests(unittest.TestCase):
    def test_check_footnote_text_passes_when_matched_and_fails_on_loss(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "chapters").mkdir()
            (root / "src" / "ch1.blocks.md").write_text(
                "<<p12|footnote|bbox=[50,960,500,990]>>\n"
                "$^1$ See Hardy and Littlewood for details.\n"
                "<<p15|footnote|bbox=[50,900,500,940]>>\n"
                "$^2$ This second note discusses convergence.\n",
                encoding="utf-8",
            )
            (root / "chapters" / "ch01.tex").write_text(
                r"Body\footnote{See Hardy and Littlewood for details.}" "\n"
                r"More\footnote{This second note discusses convergence.}" "\n",
                encoding="utf-8",
            )
            self.assertEqual(CHK.main([str(root), "1"]), 0)

            # Drop the second footnote -> must fail
            (root / "chapters" / "ch01.tex").write_text(
                r"Body\footnote{See Hardy and Littlewood for details.}" "\n",
                encoding="utf-8",
            )
            self.assertEqual(CHK.main([str(root), "1"]), 1)

    def test_footnote_survey_flags_low_y0_and_duplicates(self) -> None:
        dump = (
            "<<p10|footnote|bbox=[50,820,500,860]>>\n"
            "$^1$ First note sits high on the page.\n"
            "<<p20|footnote|bbox=[50,960,500,990]>>\n"
            "$^1$ Repeated number on another page.\n"
        )
        notes, found = SURV.survey_text(dump, fn_top=950.0)
        self.assertEqual(len(notes[1]), 2)
        self.assertEqual(found, {})


if __name__ == "__main__":
    unittest.main()
