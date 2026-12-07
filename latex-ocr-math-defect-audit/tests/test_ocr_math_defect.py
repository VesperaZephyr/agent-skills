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


FNSHOW = load("fnshow.py")
MATHAUDIT = load("mathaudit.py")


class OcrMathDefectTests(unittest.TestCase):
    def test_mathaudit_detects_all_four_defects_and_ignores_comments(self) -> None:
        tex = (
            r"Set $\{z \in \mathbb{C}\}; |z|<1\}$." "\n"
            r"Stolen integral $(1/\pi)^{\int_{-\infty}^{\infty}} f(t)$." "\n"
            r"Lost subscript $\int_0 < \varepsilon f(x)$." "\n"
            r"Outside diff $\int_0^1 f(t)$ dt." "\n"
            r"% commented $\{a\}; b\}$ and $x$ dx should be ignored." "\n"
        )
        hits = MATHAUDIT.scan_text(tex)
        tags = {h[1] for h in hits}
        self.assertEqual(tags, {"SEMIBR", "SUPINT", "LIMIT", "ROMAND"})
        self.assertFalse(any(h[0] == 5 for h in hits))

    def test_fnshow_cli_prints_requested_footnote(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ch01.tex"
            p.write_text("Line 1\nText\\footnote{Hello nested {braces}.}\n", encoding="utf-8")
            self.assertEqual(FNSHOW.main([f"{p}:2"]), 0)
            self.assertEqual(FNSHOW.main([f"{p}:99"]), 1)


if __name__ == "__main__":
    unittest.main()
