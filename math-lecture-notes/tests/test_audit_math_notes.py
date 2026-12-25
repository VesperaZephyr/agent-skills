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
    def test_defensive_hedges(self):
        flagged = [
            "严格来说, 需谨慎.", "准确地说, 还需讨论.", "这并不意味着我们可以略去.",
            "不能简单地认为如此.", "这里不展开.", "读者需自行验证.", "这仅为直觉.",
            "在没有额外假设的情况下应谨慎理解.", "为严谨起见, 再作提醒.",
            "请读者自行证明该引理.", "读者自行检验.", "留给读者证明.",
            "严谨起见, 这里还需检查边界条件.", "为了严谨起见, 再检查一次.",
            "这里仅作直观说明, 严格证明略去.", "证明略去.", "证明从略.",
        ]
        clean = [
            "设 $X$ 紧致.", "当 $p$ 为真映射时, 紧集的原像紧致.",
            "逐点收敛并不意味着一致收敛.", "在没有额外假设的情况下, 逆命题不成立.",
            "局部同胚未必是覆盖映射.", "若 $x=0$, 则不能简单地约去 $x$.",
            "上述结论并不意味着 $f$ 必为双射.", "下面证明略去有限项不影响收敛性.",
            "% 这里不展开.",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "test.tex"
            tex.write_text("\n".join(flagged + clean), encoding="utf-8")
            hits = [i for i in AUDIT.audit_files([tex]) if i.code == "DEFENSIVE_HEDGE"]
            self.assertEqual([i.line for i in hits], list(range(1, len(flagged)+1)))
            self.assertTrue(all(i.severity == "WARNING" for i in hits))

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

    def test_new_structural_and_category_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "ch02.tex"
            tex.write_text(
                "\\section{Demo}\n"
                "\\subsection{A}\n\\subsection{B}\n\\subsection{C}\n"
                "\\subsection{D}\n\\subsection{E}\n\\subsection{F}\n\\subsection{G}\n"
                "\\begin{example}[Euclid 空间中的单形]\n"
                "\\begin{center}\n"
                "\\begin{tabular}{cc} a & b \\\\ \\end{tabular}\n"
                "\\end{center}\n"
                "{\\heiti 证明.} 显然.\n"
                "\\end{example}\n"
                "在范畴 $\\operatorname{Comp}(\\mathcal{M}_R)$ 与 $\\mathbf{Ab}$ 中,\n\n"
                "\\[ x = y. \\]\n"
                "\\begin{proof}\n"
                "Done. $\\square$\n"
                "\\end{proof}\n",
                encoding="utf-8",
            )
            codes = {i.code for i in AUDIT.audit_files([tex])}
            for expected in (
                "BLANK_BEFORE_DISPLAY",
                "MANUAL_QED_SYMBOL",
                "ENV_IMMEDIATE_BLOCK",
                "INLINE_PROOF_IN_EXAMPLE",
                "CATEGORY_NOT_MATHSF",
                "EXCESSIVE_SUBSECTIONS",
            ):
                self.assertIn(expected, codes)

    def test_operator_case_consistency_is_flexible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            all_lower = Path(tmp) / "lower.tex"
            all_lower.write_text("$$\\ker f, \\im f, \\coker f, \\coim f, \\Im z.$$\n", encoding="utf-8")
            self.assertFalse(
                any(i.code == "OPERATOR_CASE_INCONSISTENCY" for i in AUDIT.audit_files([all_lower]))
            )

            all_upper = Path(tmp) / "upper.tex"
            all_upper.write_text("$$\\Ker f, \\Im f, \\Coker f, \\Coim f.$$\n", encoding="utf-8")
            self.assertFalse(
                any(i.code == "OPERATOR_CASE_INCONSISTENCY" for i in AUDIT.audit_files([all_upper]))
            )

            mixed = Path(tmp) / "mixed.tex"
            mixed.write_text("$$\\ker f, \\Ker g, \\operatorname{cok} f, \\Coker g.$$\n", encoding="utf-8")
            mixed_hits = [i for i in AUDIT.audit_files([mixed]) if i.code == "OPERATOR_CASE_INCONSISTENCY"]
            self.assertEqual(len(mixed_hits), 2)

    def test_all_scripts_compile_cleanly(self) -> None:
        for sp in sorted(SCRIPTS.glob("*.py")):
            with self.subTest(script=sp.name):
                py_compile.compile(str(sp), doraise=True)


if __name__ == "__main__":
    unittest.main()
