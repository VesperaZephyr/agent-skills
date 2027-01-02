from __future__ import annotations

import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "audit_latex.py"
SPEC = importlib.util.spec_from_file_location("audit_latex", SCRIPT)
assert SPEC and SPEC.loader
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


class AuditLatexTests(unittest.TestCase):
    def test_bundled_assets_match_authorized_template(self) -> None:
        assets = Path(__file__).parents[1] / "assets"
        expected = {
            "mathtranslations-translation-template.tex": (
                "2b0046b64a2ddf70961d9d7a5d19682bbc3a60acc9ae9109354d8186001ee3a1"
            ),
            "logo.pdf": (
                "8b3839adbf870a8c5e825c9f004125816835bbb321617e619e5f589b672fc8d5"
            ),
        }

        for name, digest in expected.items():
            with self.subTest(asset=name):
                content = (assets / name).read_bytes()
                self.assertEqual(digest, hashlib.sha256(content).hexdigest())

    def test_clean_project(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text(
                "\\label{thm:one}\n"
                "由定理~\\ref{thm:one}可知。\\cite{sample}\n"
                "\\includegraphics{plot}\n",
                encoding="utf-8",
            )
            (root / "refs.bib").write_text(
                "@book{sample, title={Example}}\n", encoding="utf-8"
            )
            (root / "plot.png").write_bytes(b"not-a-real-png")

            errors, warnings = AUDIT.audit(root)

            self.assertEqual([], errors)
            self.assertEqual([], warnings)

    def test_reports_structural_problems(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text(
                "\\label{dup}\\label{dup}\n"
                "\\ref{missing}\\cite{unknown}\n"
                "见定理 2.3。TODO\n"
                "\\includegraphics{absent}\n",
                encoding="utf-8",
            )

            errors, warnings = AUDIT.audit(root)

            self.assertTrue(any("duplicate label" in item for item in errors))
            self.assertTrue(any("undefined reference" in item for item in errors))
            self.assertTrue(any("undefined citation" in item for item in errors))
            self.assertTrue(any("missing graphic" in item for item in errors))
            self.assertTrue(any("hard-coded reference" in item for item in warnings))
            self.assertTrue(any("unresolved marker" in item for item in warnings))

    def test_ignores_macro_parameter_references(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text(
                "\\newcommand{\\row}[1]{\\pageref*{#1}}\n",
                encoding="utf-8",
            )

            errors, warnings = AUDIT.audit(root)

            self.assertEqual([], errors)
            self.assertEqual([], warnings)

    def test_mathtranslations_profile_accepts_core_contract(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            metadata = {
                "BookTitleCN": "拓扑学",
                "BookTitleEN": "Topology",
                "OriginalAuthor": "Example Author",
                "OriginalEdition": "2nd edition",
                "OriginalPublisher": "Example Press",
                "OriginalYear": "2025",
                "Translator": "Example Translator",
                "ModelUsed": "Example Model",
                "TranslationDate": "22 Aug 2026",
            }
            metadata_tex = "\n".join(
                f"\\newcommand{{\\{key}}}{{{value}}}"
                for key, value in metadata.items()
            )
            (root / "main.tex").write_text(
                "% !TeX program = xelatex\n"
                "\\documentclass[UTF8,12pt,fontset=none]{ctexart}\n"
                "\\newcommand{\\newterm}[3]{#2 (#3)}\n"
                "\\newcommand{\\printterminology}{}\n"
                "\\newcommand{\\longprooflink}[2]{#2}\n"
                "\\newenvironment{longproof}[2]{}{}\n"
                "\\newenvironment{exercises}{}{}\n"
                "\\newenvironment{answers}[1]{}{}\n"
                "\\usepackage{tikz-cd}\n"
                "\\def\\fonts{FandolSong FandolKai FandolFang cmunrm.otf}\n"
                "\\def\\links{linkcolor=MidnightBlue,citecolor=BrickRed,"
                "urlcolor=MidnightBlue,linktoc=all}\n"
                f"{metadata_tex}\n"
                "\\begin{document}\n"
                "\\newterm{topology}{拓扑}{topology}.\n"
                "封面:\\Translator\\ 翻译及重排.\n"
                "\\longprooflink{main-proof}{查看证明}\n"
                "\\begin{longproof}{main-proof}{主定理}证明.\\end{longproof}\n"
                "\\printterminology\n"
                "\\end{document}\n",
                encoding="utf-8",
            )

            errors, warnings = AUDIT.audit(root, profile="mathtranslations")

            self.assertEqual([], errors)
            self.assertEqual([], warnings)

    def test_mathtranslations_profile_flags_typesetting_rules(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text(
                "% !TeX program = xelatex\n"
                "\\documentclass[UTF8,12pt,fontset=none]{ctexart}\n"
                "\\begin{document}\n"
                "\\[ a+b \\]\n"
                "\\[ c+d \\]\n"
                "中文“引号”示例，附（说明）.\n"
                "% 中文注释，保留。\n"
                "1. 手动编号第一条\n"
                "2. 手动编号第二条\n"
                "\\end{document}\n",
                encoding="utf-8",
            )

            _, warnings = AUDIT.audit(root, profile="mathtranslations")

            self.assertTrue(
                any("consecutive display-math" in item for item in warnings)
            )
            self.assertTrue(any("TeX `` and ''" in item for item in warnings))
            self.assertTrue(any("enumerate" in item for item in warnings))
            punctuation = [item for item in warnings if "half-width" in item]
            self.assertEqual(len(punctuation), 1)
            for character in "，（）":
                self.assertIn(character, punctuation[0])

    def test_mathtranslations_profile_reports_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text(
                "\\documentclass{article}\n"
                "\\newcommand{\\newterm}[3]{#2}\n"
                "\\newcommand{\\printterminology}{}\n"
                "\\begin{document}\n"
                "\\newterm{bad key}{术语}{term}。\n"
                "\\newterm{bad key}{术语}{term}。\n"
                "\\longprooflink{missing-proof}{查看证明}\n"
                "\\end{document}\n",
                encoding="utf-8",
            )

            errors, warnings = AUDIT.audit(root, profile="mathtranslations")

            self.assertTrue(any("terminology key" in item for item in errors))
            self.assertTrue(any("long-proof key" in item for item in errors))
            self.assertTrue(any("half-width" in item and "'。'" in item for item in warnings))
            self.assertTrue(any("XeLaTeX" in item for item in warnings))
            self.assertTrue(any("printterminology" in item for item in warnings))

    def test_mathtranslations_profile_accepts_cls_project(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "mathtranslation.cls").write_text(
                "\\newcommand{\\newterm}[3]{#2 (#3)}\n"
                "\\newcommand{\\printterminology}{}\n"
                "\\newcommand{\\longprooflink}[2]{#2}\n"
                "\\newenvironment{longproof}[2]{}{}\n"
                "\\newenvironment{exercises}{}{}\n"
                "\\newenvironment{answers}[1]{}{}\n"
                "\\def\\fonts{FandolSong FandolKai FandolFang}\n"
                "\\usepackage{tikz-cd}\n"
                "\\newcommand{\\makecover}{}\n"
                "\\newcommand{\\makecontents}{}\n"
                "\\newcommand{\\makebibliography}{}\n"
                "\\def\\cover{\\Translator\\ 翻译及重排}\n",
                encoding="utf-8",
            )
            (root / "refs.bib").write_text(
                "@book{sample, title={Example}}\n", encoding="utf-8"
            )
            (root / "tools").mkdir()
            (root / "tools" / "build.sh").write_text(
                "#!/usr/bin/env bash\nxelatex main && biber main && xelatex main\n",
                encoding="utf-8",
            )
            (root / "main.tex").write_text(
                "% !TeX program = xelatex\n"
                "\\documentclass[BookTitleCN={示例},BookTitleEN={Example},"
                "OriginalAuthor={A},OriginalEdition={1st},OriginalPublisher={P},"
                "OriginalYear={2024},Translator={T},ModelUsed={M},"
                "TranslationDate={2026}]{mathtranslation}\n"
                "\\addbibresource{refs.bib}\n"
                "\\begin{document}\n"
                "\\makecover\n"
                "\\frontmatter\n"
                "\\makecontents\n"
                "\\mainmatter\n"
                "\\chapter{引言}\n"
                "正文内容.\\newterm{example}{示例}{example}.\n"
                "\\makebibliography\n"
                "\\printterminology\n"
                "\\end{document}\n",
                encoding="utf-8",
            )

            errors, warnings = AUDIT.audit(root, profile="mathtranslations")

            self.assertEqual([], errors)
            self.assertEqual([], warnings)

    def test_flags_math_prose_calques_without_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text(
                "我们将 $V$ 识别为 $V^{**}$.\n"
                "我们写 $f = u + iv$.\n"
                "函数 $f$ 在无穷远处湮没.\n"
                "该映射将 $x$ 送到 $x^2$, 且保存测度.\n"
                "该对象直到一个同构是唯一的. 我们观察到这很显然.\n"
                "% 注释里的湮没与识别为应忽略.\n"
                "若函数 $f$ 在无穷远处消失或在无穷远处消没, 记 $g = f$, 将 $V$ 与 $V^{**}$ 等同.\n",
                encoding="utf-8",
            )

            errors, warnings = AUDIT.audit(root)

            self.assertEqual([], errors)
            calque_warnings = [w for w in warnings if "prose calque" in w]
            self.assertEqual(len(calque_warnings), 7)
            self.assertTrue(any("识别为" in w for w in calque_warnings))
            self.assertTrue(any("我们写 $" in w for w in calque_warnings))
            self.assertTrue(any("湮没" in w for w in calque_warnings))
            self.assertTrue(any("送到" in w for w in calque_warnings))
            self.assertTrue(any("保存测度" in w for w in calque_warnings))
            self.assertTrue(any("直到一个同构" in w for w in calque_warnings))
            self.assertTrue(any("观察到" in w for w in calque_warnings))
            self.assertFalse(any("消失" in w and "main.tex:7" in w for w in calque_warnings))

    def test_flags_transliterated_eponymous_terms_without_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text(
                "设 $H$ 为希尔伯特空间, $B$ 为巴拿赫空间.\n"
                "由里斯表示定理、格罗滕迪克群与霍奇猜想可得结论.\n"
                "考虑阿贝尔群、李群与 Abelian 范畴.\n"
                "% 注释中的希尔伯特空间应忽略.\n"
                "大卫·希尔伯特于 1900 年提出 23 个问题.\n"
                "设 $H$ 为 Hilbert 空间, $B$ 为 Banach 空间, 满足 Riesz 表示定理、Grothendieck 群与 Hodge 猜想, 记陈类为 $c_1$.\n",
                encoding="utf-8",
            )

            errors, warnings = AUDIT.audit(root)

            self.assertEqual([], errors)
            ep_warnings = [w for w in warnings if "eponymous name" in w]
            self.assertEqual(len(ep_warnings), 8)
            for token in ("希尔伯特空间", "巴拿赫空间", "里斯表示", "格罗滕迪克群", "霍奇猜想", "阿贝尔群", "李群", "Abelian 范畴"):
                self.assertTrue(any(token in w for w in ep_warnings), token)
            self.assertFalse(any("main.tex:5" in w for w in ep_warnings))
            self.assertFalse(any("main.tex:6" in w for w in ep_warnings))

    def test_optional_arg_macro_labels_and_pair_labels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "custom.cls").write_text(
                r"\newcommand{\mtfigure}[4][0.8]{\begin{figure}\caption{#3}\label{#4}\end{figure}}" "\n"
                r"\newcommand{\mtfigurepair}[6]{\label{#3}\label{#6}}" "\n",
                encoding="utf-8",
            )
            (root / "main.tex").write_text(
                r"\mtfigure[0.6]{img}{Cap}{fig:1.1}" "\n"
                r"\mtfigure{img2}{Cap2}{fig:1.2}" "\n"
                r"\mtfigurepair{a}{b}{fig:1.3}{c}{d}{fig:1.4}" "\n"
                r"\ref{fig:1.1}\ref{fig:1.2}\ref{fig:1.3}\ref{fig:1.4}\ref{fig:9.9}" "\n",
                encoding="utf-8",
            )
            errors, _ = AUDIT.audit(root)
            self.assertFalse(any("fig:1." in e for e in errors), errors)
            self.assertTrue(any("fig:9.9" in e for e in errors), errors)

    def test_newterm_duplicate_and_swallow_checked_on_all_templates(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "custom.cls").write_text(
                r"\newcommand{\newterm}[3]{\refstepcounter{c}\label{#1}}" "\n",
                encoding="utf-8",
            )
            (root / "main.tex").write_text(
                r"\newterm{foo}{甲}{alpha}\newterm{foo}{甲}{alpha}" "\n",
                encoding="utf-8",
            )
            errors, _ = AUDIT.audit(root)
            self.assertTrue(any("does not emit #2" in e for e in errors), errors)
            self.assertTrue(any("duplicate \\newterm key 'foo'" in e for e in errors), errors)

    def test_log_patterns_catch_hyperref_amsmath_amsthm_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.tex").write_text("ok\n", encoding="utf-8")
            (root / "main.log").write_text(
                "Package hyperref Warning: Token not allowed in a PDF string (Unicode):\n"
                "Package amsmath Warning: Bracket group [V,W] at formula start!\n"
                "Package amsthm Warning: The \\qedhere command may not work correctly here.\n",
                encoding="utf-8",
            )
            errors, warnings = AUDIT.audit(root)
            self.assertEqual([], errors)
            self.assertTrue(any("Token not allowed in a PDF string" in w for w in warnings), warnings)
            self.assertTrue(any("Bracket group" in w for w in warnings), warnings)
            self.assertTrue(any("qedhere" in w for w in warnings), warnings)


if __name__ == "__main__":
    unittest.main()
