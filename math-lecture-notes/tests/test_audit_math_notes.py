from __future__ import annotations

import importlib.util
import py_compile
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).parents[1] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name[:-3], SCRIPTS / name)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


AUDIT = load("audit_math_notes.py")


class AuditMathNotesTests(unittest.TestCase):
    def test_detects_micro_verb_calques_and_transliterated_eponyms(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "ch01.tex"
            tex.write_text(
                "\\begin{theorem}[Riesz 表示定理]\n"
                "设 $H$ 为希尔伯特空间, 我们将 $V$ 识别为 $V^{**}$, 我们写 $f = u + iv$.\n"
                "若 $f$ 在无穷远处湮没, 且映射将 $x$ 送到 $x^2$, 该对象直到一个同构唯一, 我们观察到其表现良好.\n"
                "考虑巴拿赫空间、格罗滕迪克群、霍奇猜想与李群.\n"
                "\\end{theorem}\n"
                "\\begin{proof}\n"
                "大卫·希尔伯特于 1900 年提出若干问题.\n"
                "若 $f$ 在无穷远处消失或在无穷远处消没, 记 $g = f$, 设 $H$ 为 Hilbert 空间, 陈类记为 $c_1$.\n"
                "\\end{proof}\n",
                encoding="utf-8",
            )
            issues = AUDIT.audit_files([tex])
            awk = [i for i in issues if i.code == "AWKWARD_MATH_TERM"]
            ep = [i for i in issues if i.code == "EPONYMOUS_TRANSLITERATION"]

            self.assertGreaterEqual(len(awk), 6)
            self.assertGreaterEqual(len(ep), 2)
            # Proof lines (biographical Hilbert, 消失/消没, Hilbert 空间, 陈类) must be clean
            self.assertFalse(any(i.line >= 7 for i in awk))
            self.assertFalse(any(i.line >= 7 for i in ep))

    def test_all_scripts_compile_cleanly(self) -> None:
        for sp in sorted(SCRIPTS.glob("*.py")):
            with self.subTest(script=sp.name):
                py_compile.compile(str(sp), doraise=True)


if __name__ == "__main__":
    unittest.main()
