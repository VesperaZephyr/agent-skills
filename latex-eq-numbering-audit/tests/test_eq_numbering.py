from __future__ import annotations

import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).parents[1] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name[:-3], SCRIPTS / name)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TL = load("textlayer_eqseq.py")
TRI = load("triangulate_eqnums.py")
VS = load("verify_sections.py")


class EqNumberingTests(unittest.TestCase):
    def test_textlayer_normalize_handles_arabic_primes_roman_and_ocr_I(self) -> None:
        self.assertEqual(TL.normalize("(12)"), (12, 0))
        self.assertEqual(TL.normalize("(3')"), (3, 1))
        self.assertEqual(TL.normalize("(I)''"), (1, 2))
        self.assertEqual(TL.normalize("(iv)"), ("iv", 0))
        self.assertIsNone(TL.normalize("not-a-tag"))

    def test_triangulate_verdicts_conflict_vs_agree_vs_layer_ok(self) -> None:
        rows = TRI.triangulate(
            j={"I.1": ["(1)", "(2)", "(3)"], "I.2": ["(1)", "(2)"]},
            m={"I.1": ["(1)", "(2)", "(3)"], "I.2": ["(1)", "(2)", "(3)"]},
            o={"I.1": ["1", "2"], "I.2": ["1", "2"]},
            layer={"I.1": 3, "I.2": 2},
        )
        by_key = {r["key"]: r["verdict"] for r in rows}
        self.assertEqual(by_key["I.1"], "CONFLICT")
        self.assertEqual(by_key["I.2"], "layer-ok")

    def test_all_scripts_support_help_without_hardcoded_personal_paths(self) -> None:
        for script in sorted(SCRIPTS.glob("*.py")):
            with self.subTest(script=script.name):
                txt = script.read_text(encoding="utf-8")
                self.assertNotRegex(txt, r"(?i)(?<!\w)[a-z]:[\\/](?!/)")
                self.assertNotIn("吉田耕作", txt)
                res = subprocess.run(
                    [sys.executable, str(script), "--help"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
    unittest.main()
