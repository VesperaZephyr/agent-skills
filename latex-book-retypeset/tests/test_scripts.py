from __future__ import annotations

import importlib.util
import py_compile
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"


def load_script(name: str):
    path = SCRIPTS_DIR / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LABEL_NUM = load_script("audit_label_numbers.py")
PUNCT = load_script("unify_punct_halfwidth.py")
LINKS = load_script("audit_internal_links.py")
LOG4 = load_script("audit_log_4pass.py")
DISP = load_script("audit_display_paragraphs.py")


class ProjectGateTests(unittest.TestCase):
    def test_child_aux_cycle_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "chap").mkdir()
            aux = root / "main.aux"
            aux.write_text(r"\@input{chap/a.aux}", encoding="utf8")
            (root / "chap/a.aux").write_text(r"\@input{chap/b.aux}", encoding="utf8")
            child = root / "chap/b.aux"
            child.write_text("\\@input{main.aux}\n\\newlabel{t}{{1}{2}}\n", encoding="utf8")
            (root / "main.tex").write_text(r"\ref{t}\ref{missing}", encoding="utf8")
            labels, total, problems = LINKS.audit_project(str(aux), str(root))
            self.assertEqual({"t"}, set(labels))
            self.assertEqual(2, total)
            self.assertEqual(["missing"], [row[-1] for row in problems])
            child.unlink()
            with self.assertRaises(FileNotFoundError):
                LINKS.read_labels(str(aux))

    def test_vertical_overflow(self):
        log = r"Overfull \vbox (15.0pt too high) has occurred while \output is active"
        for allow in (True, False):
            results, failed = LOG4.audit_log_text(log, allow_overfull=allow)
            self.assertTrue(results["Overfull vbox"])
            self.assertEqual(not allow, failed)


class AuditLabelNumbersTests(unittest.TestCase):
    def test_checks_single_two_and_three_level_prefixed_labels(self) -> None:
        aux = (
            r"\newlabel{thm:3.4}{{3.4}{12}}" "\n"
            r"\newlabel{sec:2}{{2}{5}}" "\n"
            r"\newlabel{prop:IV.4.20}{{4.20}{88}}" "\n"
            r"\newlabel{item:2.1.3}{{{(3)}}{19}}" "\n"
            r"\newlabel{bib:7}{{7}{120}}" "\n"
            r"\newlabel{chap:IV}{{IV}{70}}" "\n"
            r"\newlabel{exer:R1}{{1}{115}}" "\n"
        )
        checked, bad = LABEL_NUM.audit_aux_text(aux)
        self.assertEqual(checked, 4)
        self.assertEqual(bad, [])

    def test_catches_two_level_single_level_and_item_mismatches(self) -> None:
        aux = (
            r"\newlabel{thm:3.4}{{3.5}{12}}" "\n"
            r"\newlabel{eq:7}{{8}{20}}" "\n"
            r"\newlabel{prop:IV.4.20}{{4.19}{88}}" "\n"
            r"\newlabel{item:2.1.3}{{{(2)}}{19}}" "\n"
        )
        checked, bad = LABEL_NUM.audit_aux_text(aux)
        self.assertEqual(checked, 4)
        self.assertEqual(len(bad), 4)
        names = {row[0] for row in bad}
        self.assertEqual(names, {"thm:3.4", "eq:7", "prop:IV.4.20", "item:2.1.3"})

    def test_roman_as_is_mode_and_cli_exit_code(self) -> None:
        aux_ok = r"\newlabel{prop:IV.4.20}{{IV.4.20}{88}}" "\n"
        aux_bad = r"\newlabel{prop:IV.4.20}{{V.4.20}{88}}" "\n"
        checked_ok, bad_ok = LABEL_NUM.audit_aux_text(aux_ok, roman_as_is=True)
        self.assertEqual(checked_ok, 1)
        self.assertEqual(bad_ok, [])
        checked_bad, bad_bad = LABEL_NUM.audit_aux_text(aux_bad, roman_as_is=True)
        self.assertEqual(checked_bad, 1)
        self.assertEqual(len(bad_bad), 1)

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "main.aux"
            p.write_text(aux_bad, encoding="utf-8")
            rc = LABEL_NUM.main([str(p), "--roman-as-is"])
            self.assertEqual(rc, 1)
            p.write_text(aux_ok, encoding="utf-8")
            rc = LABEL_NUM.main([str(p), "--roman-as-is"])
            self.assertEqual(rc, 0)


class UnifyPunctHalfwidthTests(unittest.TestCase):
    def test_tex_ligature_quotes_comments_and_verbatim_protection(self) -> None:
        src = (
            "设 $x$ 满足“条件”（见注），且有 50\\%，如下：\n"
            "a + b \\\\% 注释里的，。不要改！\n"
            "% 整行注释，也保留。\n"
            "\\begin{verbatim}\n"
            "代码里的，。和“引号”不变。\n"
            "\\end{verbatim}\n"
            "正文继续：「示例」、完毕。\n"
        )
        new_text, counts, changed = PUNCT.transform_text(
            src, dict(PUNCT.DEFAULT_MAP), punctuate_comments=False
        )
        self.assertIn("``条件''(见注),且有 50\\%,如下:", new_text)
        self.assertIn("a + b \\\\% 注释里的，。不要改！", new_text)
        self.assertIn("% 整行注释，也保留。", new_text)
        self.assertIn("代码里的，。和“引号”不变。", new_text)
        self.assertIn("正文继续:``示例'',完毕.", new_text)
        self.assertEqual(changed, 2)
        self.assertGreater(counts["“"], 0)

    def test_preserves_single_bom_and_crlf_without_duplicating_bom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "bom.tex"
            bak_dir = Path(tmp) / "bak"
            original = "\ufeff中文，句子。\r\n第二行（测试）。\r\n"
            tex.write_bytes(original.encode("utf-8"))
            self.assertTrue(tex.read_bytes().startswith(b"\xef\xbb\xbf"))

            rc = PUNCT.main([str(tex), "--apply", "--backup-dir", str(bak_dir)])
            self.assertEqual(rc, 0)

            out_bytes = tex.read_bytes()
            # Exactly ONE BOM, never doubled
            self.assertTrue(out_bytes.startswith(b"\xef\xbb\xbf"))
            self.assertFalse(out_bytes.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"))
            # CRLF preserved
            self.assertIn(b"\r\n", out_bytes)
            self.assertEqual(
                out_bytes.decode("utf-8-sig"),
                "中文,句子.\r\n第二行(测试).\r\n",
            )
            self.assertTrue((bak_dir / "bom.tex.bak-punct").is_file())

    def test_dry_run_and_report_do_not_modify_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "sample.tex"
            raw = "原文，不改。\n"
            tex.write_text(raw, encoding="utf-8")
            PUNCT.main([str(tex), "--report"])
            self.assertEqual(tex.read_text(encoding="utf-8"), raw)
            PUNCT.main([str(tex)])
            self.assertEqual(tex.read_text(encoding="utf-8"), raw)


class AuditInternalLinksTests(unittest.TestCase):
    def test_ignores_comments_and_macro_params_and_supports_all_ref_cmds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.aux").write_text(
                r"\newlabel{thm:1}{{1.1}{3}}" "\n"
                r"\newlabel{eq:1}{{1.2}{4}}" "\n"
                r"\newlabel{item:1}{{{(1)}}{5}}" "\n"
                r"\newlabel{bib:2}{{2}{90}}" "\n",
                encoding="utf-8",
            )
            (root / "main.tex").write_text(
                r"\newcommand{\myref}[1]{\ref{#1}}" "\n"
                r"See \ref{thm:1}, \ref*{thm:1}, \eqref{eq:1}, \pageref{thm:1}," "\n"
                r"\pageref*{thm:1}, \autoref{thm:1}, \cref{thm:1,eq:1}, \Cref{item:1}," "\n"
                r"and \hyperref[bib:2]{[2]}." "\n"
                r"50\% valid \ref{thm:1} \\% commented \ref{missing:comment}" "\n"
                r"% \eqref{missing:comment2}" "\n",
                encoding="utf-8",
            )
            # Backup directory must be skipped
            (root / "bak").mkdir()
            (root / "bak" / "old.tex").write_text(r"\ref{ghost}", encoding="utf-8")

            labels, total, problems = LINKS.audit_project(
                str(root / "main.aux"), str(root)
            )
            self.assertEqual(len(labels), 4)
            self.assertEqual(total, 11)
            self.assertEqual(problems, [])
            self.assertEqual(
                LINKS.main(["--aux", str(root / "main.aux"), "--root", str(root), "--quiet"]),
                0,
            )

    def test_reports_missing_targets_and_survives_unclosed_braces(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.aux").write_text(
                r"\newlabel{thm:1}{{1.1}{3}}" "\n", encoding="utf-8"
            )
            (root / "main.tex").write_text(
                r"\cref{thm:1,missing:a} \hyperref[missing:b]{B} \ref{unclosed" "\n",
                encoding="utf-8",
            )
            _, _, problems = LINKS.audit_project(str(root / "main.aux"), str(root))
            keys = {p[3] for p in problems}
            self.assertEqual(keys, {"missing:a", "missing:b"})
            self.assertEqual(
                LINKS.main(["--aux", str(root / "main.aux"), "--root", str(root), "--quiet"]),
                1,
            )


class AuditLog4PassTests(unittest.TestCase):
    def test_detects_all_failure_modes_and_ignores_benign_rerunfilecheck(self) -> None:
        clean_log = (
            "This is XeTeX, Version 3.141592653\n"
            "Package: rerunfilecheck 2022-07-10 v1.10 Rerun checks for auxiliary files\n"
            "Output written on main.pdf (120 pages).\n"
        )
        results, failed = LOG4.audit_log_text(clean_log)
        self.assertFalse(failed)
        self.assertTrue(all(len(v) == 0 for v in results.values()))

        dirty_log = (
            "Underfull \\vbox (badness 10000) detected at line 8\n"
            "! Undefined control sequence.\n"
            "./chapters/ch01.tex:42: Undefined control sequence.\n"
            "Missing character: There is no 暅 (U+6685) in font FandolSong!\n"
            "LaTeX Warning: Label `thm:1' multiply defined.\n"
            "LaTeX Warning: Reference `thm:99' on page 5 undefined on input line 10.\n"
            "LaTeX Warning: Citation `foo2020' on page 6 undefined on input line 12.\n"
            "pdfTeX warning (dest): name{page.9} has been referenced but does not exist, replaced by a fixed one\n"
            "LaTeX Warning: Label(s) may have changed. Rerun to get cross-references right.\n"
            "Overfull \\vbox (3pt too high) detected at line 11\n"
            "Overfull \\hbox (12.3pt too wide) in paragraph at lines 10--12\n"
        )
        results, failed = LOG4.audit_log_text(dirty_log)
        self.assertTrue(failed)
        for title, matches in results.items():
            self.assertEqual(len(matches), 1, f"expected 1 match for {title}")

    def test_allow_overfull_flag_in_audit_only_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            orig_cwd = Path.cwd()
            log = Path(tmp) / "main.log"
            log.write_text(
                "Overfull \\hbox (5.0pt too wide) in paragraph at lines 1--2\n",
                encoding="utf-8",
            )
            try:
                import os

                os.chdir(tmp)
                self.assertEqual(LOG4.main(["main.tex", "--audit-only"]), 1)
                self.assertEqual(
                    LOG4.main(["main.tex", "--audit-only", "--allow-overfull"]), 0
                )
            finally:
                os.chdir(orig_cwd)


class AuditDisplayParagraphsTests(unittest.TestCase):
    def test_flags_blank_lines_around_displays_and_items_skips_verbatim(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / "ch.tex"
            tex.write_text(
                "Lead-in prose\n"
                "\n"
                "\\[\n"
                "x = 1\n"
                "\\]\n"
                "\n"
                "Continuation prose.\n"
                "\\item\n"
                "\n"
                "\\begin{align*}\n"
                "a &= b\n"
                "\\end{align*}\n"
                "\\begin{verbatim}\n"
                "ignored\n"
                "\n"
                "\\[\n"
                "\\end{verbatim}\n",
                encoding="utf-8",
            )
            hits = list(DISP.scan(tex))
            self.assertEqual(len(hits), 3)


class RepoIntegrityTests(unittest.TestCase):
    def test_all_scripts_compile_cleanly(self) -> None:
        scripts = sorted(SCRIPTS_DIR.glob("*.py"))
        self.assertGreaterEqual(len(scripts), 20)
        for script in scripts:
            with self.subTest(script=script.name):
                with tempfile.TemporaryDirectory() as cache:
                    py_compile.compile(str(script), cfile=str(Path(cache) / (script.stem + ".pyc")), doraise=True)

    def test_compare_index_ledgers_and_gen_tikz_curve_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src.tsv"
            tgt = Path(tmp) / "tgt.tsv"
            src.write_text(
                "index\tpath\tlocator\nmain\tgroup\t12\nmain\tring\t20\n",
                encoding="utf-8",
            )
            tgt.write_text(
                "index\tpath\tlocator\nmain\tgroup\t12\nmain\tfield\t30\n",
                encoding="utf-8",
            )
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "compare_index_ledgers.py"), str(src), str(tgt)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("paired", res.stdout)
            self.assertIn("source_only", res.stdout)
            self.assertIn("target_only", res.stdout)

        res2 = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "gen_tikz_curve.py"), "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(res2.returncode, 0, res2.stderr)


if __name__ == "__main__":
    unittest.main()
