from __future__ import annotations

import importlib.util
import py_compile
import subprocess
import sys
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


AUDIT = load("lecture_notes_audit.py")


class ExamPassingTests(unittest.TestCase):
    def test_math_notes_flags_micro_verb_calques_and_transliterated_eponyms(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "math_notes.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\begin{document}\r\n"
                    "我们将 $V$ 识别为 $V^{**}$, 我们写 $f = u + iv$.\r\n"
                    "若 $f$ 在无穷远处湮没, 该映射将 $x$ 送到 $x^2$, 且在希尔伯特空间与阿贝尔群上成立.\r\n"
                    "大卫·希尔伯特提出若干问题, 且 $f$ 在无穷远处消失, 记 $g = f$, 设 $H$ 为 Hilbert 空间.\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            auditor = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="math")
            issues, stats = auditor.run()
            calques = [i for i in issues if i.code == "prose-calque"]
            eponyms = [i for i in issues if i.code == "eponymous-transliteration"]
            self.assertEqual(stats["prose_calques"], 4)
            self.assertEqual(len(calques), 4)
            self.assertEqual(stats["eponymous_transliterations"], 2)
            self.assertEqual(len(eponyms), 2)
            # Clean line 5 must have zero calque/eponym warnings
            self.assertFalse(any(i.line == 5 for i in calques + eponyms))

    def test_physics_subject_exempts_standard_chinese_physics_eponyms(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "phys_notes.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\begin{document}\r\n"
                    "在静电场与磁场中, 由高斯定理与洛伦兹力公式, 结合光子能量与波长关系可知.\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            auditor = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="physics")
            issues, stats = auditor.run()
            self.assertEqual(stats["eponymous_transliterations"], 0)
            self.assertFalse(any(i.code == "eponymous-transliteration" for i in issues))

    def test_all_scripts_compile_and_support_help(self) -> None:
        scripts = sorted(SCRIPTS.glob("*.py"))
        self.assertGreaterEqual(len(scripts), 8)
        for sp in scripts:
            with self.subTest(script=sp.name):
                py_compile.compile(str(sp), doraise=True)
                res = subprocess.run(
                    [sys.executable, str(sp), "--help"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=5,
                    check=False,
                )
                self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
    unittest.main()
