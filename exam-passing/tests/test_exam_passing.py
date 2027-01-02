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
    def test_inline_tikz_is_counted_separately_from_figure_wrappers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "figures.tex"
            tex.write_text(
                "\\begin{document}\n"
                r"% \begin{tikzpicture}" "\n"
                r"\begin{center}\begin{tikzpicture}\end{tikzpicture}\end{center}" "\n"
                r"\begin{figure}\begin{tikzpicture}\end{tikzpicture}\end{figure}" "\n"
                r"\end{document}" "\n",
                encoding="utf-8",
            )
            _, stats = AUDIT.Auditor(str(tex)).run()
            self.assertEqual(stats["vector_figures"], 1)
            self.assertEqual(stats["tikz_pictures"], 2)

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

    def test_audit_auto_detects_cs_subject(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "cs_notes.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\begin{document}\r\n"
                    "该算法的时间复杂度为 $O(n\\log n)$, 散列表用链地址法解决冲突.\r\n"
                    "进程与线程共享虚拟内存空间, 信号量用于同步与互斥.\r\n"
                    "TCP 使用滑动窗口与拥塞控制, 数据链路层负责差错控制.\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            auditor = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="auto")
            issues, _stats = auditor.run()
            self.assertEqual(auditor.subject, "cs")
            self.assertFalse(any(i.code == "prose-calque" for i in issues))
            explicit = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="cs")
            self.assertEqual(explicit.subject, "cs")

    def test_scaffold_init_title_handles_nested_braces(self) -> None:
        scaffold = load("lecture_notes_scaffold.py")
        template = (
            r"\documentclass{article}" "\r\n"
            r"\title{\Huge\bfseries\color{primary} [课程名]期末复习}" "\r\n"
            r"\begin{document}" "\r\n"
            r"\end{document}" "\r\n"
        )
        self.assertEqual(
            scaffold.replace_title(template, "2027 考研 408 数据结构复习讲义"),
            r"\documentclass{article}" "\r\n"
            r"\title{2027 考研 408 数据结构复习讲义}" "\r\n"
            r"\begin{document}" "\r\n"
            r"\end{document}" "\r\n",
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "skeleton.tex"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS / "lecture_notes_scaffold.py"), "init",
                 "--out", str(out), "--course", "数据结构", "--title", "自定义标题"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            lines = out.read_bytes().decode("utf-8").splitlines()
            title_lines = [ln for ln in lines if ln.startswith(r"\title{")]
            self.assertEqual(len(title_lines), 1)
            self.assertEqual(title_lines[0], r"\title{自定义标题}")
            self.assertNotIn("自定义标题} 数据结构期末复习}", out.read_bytes().decode("utf-8"))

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

    def test_audit_catches_cs_layout_and_density_defects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "cs_bad.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\fancyhead[L]{操作系统期末复习}\r\n"
                    "\\title{2027 考研 408 操作系统复习讲义}\r\n"
                    "\\begin{document}\r\n"
                    "\\section{同步与内存}\r\n"
                    "\\subsection{甲}\r\n\\subsection{乙}\r\n\\subsection{丙}\r\n"
                    "测试 '' , 以及 28µs.\r\n"
                    "\\begin{method}[某方法]\r\n"
                    "\\begin{enumerate}\r\n\\item 第一步\r\n\\end{enumerate}\r\n"
                    "\\end{method}\r\n"
                    "\\begin{example}[2024 统考真题 第1题]\r\n"
                    "下列说法正确的是( ).\r\n"
                    "I. 第一条描述较长的内容\r\n"
                    "II. 第二条描述较长的内容\r\n"
                    "\\begin{tasks}(4)\r\n"
                    "\\task 这是一个明显超过十二个字的较长中文选项描述\r\n"
                    "\\task 仅 II\r\n"
                    "\\end{tasks}\r\n"
                    "\\end{example}\r\n"
                    "\\begin{solution}\r\n选 A.\r\n\\end{solution}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            auditor = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="cs")
            issues, _ = auditor.run()
            codes = {i.code for i in issues}
            for expected in (
                "stale-header",
                "method-structure",
                "tasks-cramped",
                "bare-roman-items",
                "chapter-density",
                "unicode-micro",
            ):
                self.assertIn(expected, codes)

    def test_geofig_labels_and_unicode_unit_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "phys_geo_unit.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\begin{document}\r\n"
                    "由 \\cref{fig:wave} 可知, 温度 27℃, 电阻 $R=10Ω$, 波长 5000Å, 倾角 30°.\r\n"
                    "\\begin{geofig}{fig:wave}{示例波形}\r\n"
                    "\\begin{tikzpicture}\\draw (0,0)--(1,1);\\end{tikzpicture}\r\n"
                    "\\end{geofig}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            auditor = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="physics")
            issues, stats = auditor.run()
            self.assertEqual(stats["undefined_refs"], 0)
            self.assertFalse(any(i.code == "ref-undefined" for i in issues))
            unit_issues = [i for i in issues if i.code == "unicode-unit"]
            self.assertEqual(len(unit_issues), 1)
            clean = Path(tmp) / "phys_clean.tex"
            clean.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\begin{document}\r\n"
                    "温度 \\qty{27}{\\celsius}, 电阻 $R=10\\,\\Omega$, 角度 $30^\\circ$.\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            c_issues, _ = AUDIT.Auditor(str(clean), eol_mode="crlf", subject="physics").run()
            self.assertFalse(any(i.code == "unicode-unit" for i in c_issues))

    def test_detect_plot_tools_recommendation_and_cli_json(self) -> None:
        import json as _json

        mod = load("detect_plot_tools.py")
        # Priority order: mathematica > matlab > asymptote > python > gnuplot
        mock_all = {
            "tikz": {"available": True},
            "mathematica": {"available": True},
            "matlab": {"available": True},
            "asymptote": {"available": True},
            "python": {"available": True},
            "gnuplot": {"available": False},
        }
        rec1 = mod.recommend_backend(mock_all)
        self.assertEqual(rec1["2d_schematic"], "tikz")
        self.assertEqual(rec1["3d_and_scientific"], "mathematica")
        self.assertEqual(rec1["fallback"], "python")

        # User preference overrides priority when available
        rec_pref = mod.recommend_backend(mock_all, prefer="python")
        self.assertEqual(rec_pref["3d_and_scientific"], "python")

        # Fallback to Python when Mathematica/MATLAB/Asymptote are absent
        mock_py_only = {
            "tikz": {"available": True},
            "mathematica": {"available": False},
            "matlab": {"available": False},
            "asymptote": {"available": False},
            "python": {"available": True},
            "gnuplot": {"available": False},
        }
        rec2 = mod.recommend_backend(mock_py_only)
        self.assertEqual(rec2["3d_and_scientific"], "python")
        self.assertEqual(rec2["fallback"], "python")

        # CLI --json returns valid JSON with required keys
        res = subprocess.run(
            [sys.executable, str(SCRIPTS / "detect_plot_tools.py"), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        payload = _json.loads(res.stdout)
        self.assertIn("tools", payload)
        self.assertIn("recommendation", payload)
        for key in ("tikz", "mathematica", "matlab", "asymptote", "python", "gnuplot"):
            self.assertIn(key, payload["tools"])

    def test_audit_catches_empty_boxed_ref_prefix_hsize_and_handwave(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "audit_new_checks.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\begin{document}\r\n"
                    "\\section{测试}\r\n"
                    "\\begin{keyconclusion}[核心结论]\r\n"
                    "\\label{kc:demo}\r\n"
                    "这是核心结论.\r\n"
                    "\\end{keyconclusion}\r\n"
                    "由定理 \\ref{kc:demo} 可知, 把结果 \\boxed{}.\r\n"
                    "\\begin{example}[教材习题 1.1]\r\n"
                    "求范数.\r\n"
                    "\\end{example}\r\n"
                    "\\begin{solution}\r\n"
                    "取使等号成立的函数得结果.\r\n"
                    "\\end{solution}\r\n"
                    "\\begin{tabularx}{\\textwidth}{>{\\hsize=0.8\\hsize}X >{\\hsize=0.8\\hsize}X c}\r\n"
                    "甲 & 乙 & 丙 \\\\\r\n"
                    "\\end{tabularx}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            auditor = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="math")
            issues, _ = auditor.run()
            codes = {i.code for i in issues}
            for expected in (
                "empty-boxed",
                "manual-ref-prefix",
                "tabularx-hsize-sum",
                "handwave-construction",
            ):
                self.assertIn(expected, codes)

    def test_math_theory_envs_satisfy_anchors_without_keyconclusion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "math_theory.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\begin{document}\r\n"
                    "\\section{赋范线性空间}\r\n"
                    "\\subsection{甲}\r\n\\subsection{乙}\r\n\\subsection{丙}\r\n"
                    "\\begin{defprop}[算子范数]\r\n\\label{dp:norm}\r\n定义算子范数.\r\n\\end{defprop}\r\n"
                    "\\begin{conceptex}[经典 Banach 空间]\r\n\\label{cex:banach}\r\n$C[a,b]$ 完备.\r\n\\end{conceptex}\r\n"
                    "由定理 \\ref{dp:norm} 与例 \\ref{cex:banach} 知.\r\n"
                    "\\begin{example}[教材习题 1.1]\r\n证完备.\r\n\\end{example}\r\n"
                    "\\begin{solution}\r\n证毕.\r\n\\end{solution}\r\n"
                    "\\begin{exercise}[教材习题 1.2]\r\n证闭.\r\n\\end{exercise}\r\n"
                    "\\begin{solution}\r\n证毕.\r\n\\end{solution}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            auditor = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="math")
            issues, _ = auditor.run()
            codes = {i.code for i in issues}
            self.assertNotIn("chapter-density", codes)
            self.assertNotIn("section-missing-anchor", codes)
            self.assertIn("manual-ref-prefix", codes)

    def test_audit_catches_bookmark_and_orphan_qed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad1 = Path(tmp) / "no_bookmark.tex"
            bad1.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\usepackage{hyperref}\r\n"
                    "\\begin{document}\r\n"
                    "\\begin{solution}\r\n"
                    "\\[ x = 1. \\]\r\n"
                    "\\end{solution}\r\n"
                    "\\begin{proof}\r\n"
                    "\\begin{enumerate}\r\n"
                    "\\item 第一步.\r\n"
                    "\\end{enumerate}\r\n"
                    "\\end{proof}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            issues1, stats1 = AUDIT.Auditor(str(bad1), eol_mode="crlf", subject="math").run()
            codes1 = {i.code for i in issues1}
            self.assertIn("missing-bookmark", codes1)
            self.assertEqual(stats1["orphan_qed"], 2)

            bad2 = Path(tmp) / "dup_bookmark.tex"
            bad2.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\usepackage{hyperref}\r\n"
                    "\\usepackage{bookmark}\r\n"
                    "\\hypersetup{bookmarks=true}\r\n"
                    "\\begin{document}\r\n"
                    "\\begin{solution}\r\n"
                    "\\[ x = 1. \\qedhere\\]\r\n"
                    "\\end{solution}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            issues2, stats2 = AUDIT.Auditor(str(bad2), eol_mode="crlf", subject="math").run()
            codes2 = {i.code for i in issues2}
            self.assertIn("hypersetup-bookmarks-dup", codes2)
            self.assertEqual(stats2["orphan_qed"], 0)

            clean = Path(tmp) / "clean_bookmark_qed.tex"
            clean.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\usepackage{hyperref}\r\n"
                    "\\usepackage{bookmark}\r\n"
                    "\\hypersetup{colorlinks=true}\r\n"
                    "\\bookmarksetup{open=true, openlevel=2, numbered=true}\r\n"
                    "\\begin{document}\r\n"
                    "\\begin{solution}\r\n"
                    "\\[ x = 1. \\qedhere\\]\r\n"
                    "\\end{solution}\r\n"
                    "\\begin{proof}\r\n"
                    "\\begin{enumerate}\r\n"
                    "\\item 第一步. \\qedhere\r\n"
                    "\\end{enumerate}\r\n"
                    "\\end{proof}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            issues3, stats3 = AUDIT.Auditor(str(clean), eol_mode="crlf", subject="math").run()
            codes3 = {i.code for i in issues3}
            self.assertNotIn("missing-bookmark", codes3)
            self.assertNotIn("hypersetup-bookmarks-dup", codes3)
            self.assertEqual(stats3["orphan_qed"], 0)

    def test_audit_catches_forward_ref_and_exempts_remark_and_warmup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "or_notes.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\usepackage{hyperref}\r\n"
                    "\\usepackage{bookmark}\r\n"
                    "\\begin{document}\r\n"
                    "\\section{单纯形法}\r\n"
                    "\\begin{example}[热身例: 2 变量线性规划]\r\n"
                    "求最大值.\r\n"
                    "\\end{example}\r\n"
                    "\\begin{solution}\r\n"
                    "由 \\cref{thm:dual} 直接得出对偶解.\r\n"
                    "\\end{solution}\r\n"
                    "\\begin{remark}\r\n"
                    "这一结论与 \\cref{thm:dual} 相关.\r\n"
                    "\\end{remark}\r\n"
                    "关于对偶视角, 后文 \\cref{thm:dual} 将展开证明.\r\n"
                    "\\section{对偶理论}\r\n"
                    "\\begin{theorem}[强对偶定理]\r\n"
                    "\\label{thm:dual}\r\n"
                    "若原问题有有限最优解, 则对偶问题亦有相等最优值.\r\n"
                    "\\end{theorem}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            issues, stats = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="math").run()
            codes = [i.code for i in issues]
            self.assertEqual(stats["forward_refs"], 1)
            self.assertIn("forward-ref", codes)
            self.assertNotIn("source-missing", codes)

    def test_audit_cs_frontmatter_calque_nested_qed_and_circled_num(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "cs_notes.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\usepackage{hyperref}\r\n"
                    "\\usepackage{bookmark}\r\n"
                    "\\begin{document}\r\n"
                    "\\section*{卷面结构与大题落点}\r\n"
                    "参见 \\cref{key:buf}.\r\n"
                    "\\section{缓冲技术}\r\n"
                    "系统缓冲区将数据传送到用户工作区耗时 $M$.\r\n"
                    "操作步骤 ① 不可缺失.\r\n"
                    "\\begin{keyconclusion}[单缓冲]\r\n"
                    "\\label{key:buf}\r\n"
                    "单缓冲耗时为 $\\max(C,T)+M$.\r\n"
                    "\\end{keyconclusion}\r\n"
                    "\\begin{solution}\r\n"
                    "\\begin{enumerate}\r\n"
                    "    \\item 计算结果:\r\n"
                    "    \\[\r\n"
                    "    T = 100. \\qedhere\r\n"
                    "    \\]\r\n"
                    "\\end{enumerate}\r\n"
                    "\\end{solution}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            issues, stats = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="cs").run()
            codes = {i.code for i in issues}
            self.assertEqual(stats["forward_refs"], 0)
            self.assertNotIn("prose-calque", codes)
            self.assertEqual(stats["orphan_qed"], 0)
            self.assertIn("unicode-circled-num", codes)

    def test_fidelity_strips_inline_tikzpicture(self) -> None:
        mod = load("check_problem_fidelity.py")
        raw = (
            "某系统中进程的虚拟地址空间如下图所示.\n"
            "\\begin{tikzpicture}\n"
            "\\node {内核区与未占用阴影标注文字};\n"
            "\\end{tikzpicture}\n"
            "请回答问题."
        )
        cleaned = mod.strip_latex_noise(raw)
        self.assertNotIn("内核区与未占用阴影标注文字", cleaned)
        self.assertIn("虚拟地址空间", cleaned)

    def test_audit_catches_section_coverage_gaps_and_exempts_physics_observe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "phys_gap.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\usepackage{hyperref}\r\n"
                    "\\usepackage{bookmark}\r\n"
                    "\\begin{document}\r\n"
                    "\\section{波的能量与能流密度}\r\n"
                    "实验中可观察到稳定的干涉条纹.\r\n"
                    "\\begin{exercise}[作业 11-选-11]\r\n"
                    "题干一\r\n"
                    "\\begin{tasks}(2)\r\n"
                    "\\task A \\task B\r\n"
                    "\\end{tasks}\r\n"
                    "\\end{exercise}\r\n"
                    "\\begin{solution}\r\n"
                    "选 $\\boxed{\\mathrm{A}}$.\r\n"
                    "\\end{solution}\r\n"
                    "\\begin{exercise}[作业 11-选-12]\r\n"
                    "题干二\r\n"
                    "\\begin{tasks}(2)\r\n"
                    "\\task A \\task B\r\n"
                    "\\end{tasks}\r\n"
                    "\\end{exercise}\r\n"
                    "\\begin{solution}\r\n"
                    "选 $\\boxed{\\mathrm{B}}$.\r\n"
                    "\\end{solution}\r\n"
                    "\\begin{exercise}[作业 11-选-13]\r\n"
                    "题干三\r\n"
                    "\\begin{tasks}(2)\r\n"
                    "\\task A \\task B\r\n"
                    "\\end{tasks}\r\n"
                    "\\end{exercise}\r\n"
                    "\\begin{solution}\r\n"
                    "选 $\\boxed{\\mathrm{A}}$.\r\n"
                    "\\end{solution}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            issues, _ = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="physics").run()
            codes = {i.code for i in issues}
            self.assertIn("section-missing-anchor", codes)
            self.assertIn("section-choice-only", codes)
            self.assertNotIn("prose-calque", codes)

    def test_audit_accepts_proof_after_example_and_exercise(self):
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "proof_pair.tex"
            tex.write_bytes(
                (
                    "\\documentclass{article}\r\n"
                    "\\begin{document}\r\n"
                    "\\section{度量空间}\r\n"
                    "\\begin{definition}[距离]\r\n"
                    "满足正定性的函数称为\\textbf{距离}.\r\n"
                    "\\end{definition}\r\n"
                    "\\begin{theorem}[压缩映射]\r\n"
                    "存在唯一不动点.\r\n"
                    "\\end{theorem}\r\n"
                    "\\begin{proof}\r\n"
                    "迭代得证.\r\n"
                    "\\end{proof}\r\n"
                    "\\begin{example}[教材习题 7.1]\r\n"
                    "证明 $A$ 有唯一不动点.\r\n"
                    "\\end{example}\r\n"
                    "\\begin{proof}\r\n"
                    "由压缩映射原理得证.\r\n"
                    "\\end{proof}\r\n"
                    "\\begin{exercise}[教材习题 7.2]\r\n"
                    "证明 $B$ 有唯一不动点.\r\n"
                    "\\end{exercise}\r\n"
                    "\\begin{proof}\r\n"
                    "同理得证.\r\n"
                    "\\end{proof}\r\n"
                    "\\begin{exercise}[教材习题 7.3]\r\n"
                    "求不动点.\r\n"
                    "\\end{exercise}\r\n"
                    "\\begin{solution}\r\n"
                    "解得 $x=\\boxed{0}$.\r\n"
                    "\\end{solution}\r\n"
                    "\\end{document}\r\n"
                ).encode("utf-8")
            )
            issues, stats = AUDIT.Auditor(str(tex), eol_mode="crlf", subject="math").run()
            codes = {i.code for i in issues}
            self.assertNotIn("problem-solution", codes)
            self.assertNotIn("problem-order", codes)
            self.assertNotIn("exercise-solution", codes)
            self.assertEqual(stats["exercise_solution_paired"], 2)
            self.assertEqual(stats["exercise_solution_total"], 2)


if __name__ == "__main__":
    unittest.main()
