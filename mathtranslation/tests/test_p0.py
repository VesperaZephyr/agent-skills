import contextlib
import io
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class BuildTests(unittest.TestCase):
    def build(self, failure="", output=True, stale=False):
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            stack.callback(os.chdir, os.getcwd())
            os.chdir(tmp)
            Path("main.tex").touch()
            log = Path("main.log")
            pdf = Path("main.pdf")
            Path("main.bcf").touch()
            Path("main.idx").touch()
            if stale:
                pdf.write_bytes(b"%PDF-1.5\n%%EOF\n")

            passes = 0

            def simulate(args, **kwargs):
                nonlocal passes
                tool = Path(args[0]).stem
                if tool == "xelatex":
                    passes += 1
                    Path("main.bcf").write_text(f"pass {passes}", encoding="utf8")
                    log.write_text("Output written on main.pdf (1 page)." if output
                                   else "No pages of output.", encoding="utf8")
                    os.utime(log, (passes, passes))
                    if output and not stale:
                        pdf.write_bytes(b"%PDF-1.5\n%%EOF\n")
                        os.utime(pdf, (passes, passes))
                return subprocess.CompletedProcess(args, 2 if tool == failure else 0, b"", b"")

            script = str(SCRIPTS / "build_and_check.py")
            with patch.object(sys, "argv", [script]), patch("subprocess.run", side_effect=simulate), \
                 contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as result:
                runpy.run_path(script, run_name="__main__")
            report = Path("_build_report.txt").read_text(encoding="utf8")
            self.assertEqual(result.exception.code == 0, "CLEAN" in report)
            return report

    def test_successful_single_page(self):
        self.assertIn("CLEAN", self.build())

    def test_failed_tools(self):
        for tool in ("xelatex", "biber", "texindy"):
            with self.subTest(tool=tool):
                self.assertIn("build steps failed", self.build(failure=tool))

    def test_missing_or_stale(self):
        self.assertIn("no positive page count", self.build(output=False))
        self.assertIn("stale final PDF", self.build(stale=True))


class SourceTests(unittest.TestCase):
    def invoke(self, root, name, *args):
        result = subprocess.run([sys.executable, SCRIPTS / name, *args], cwd=root,
                                env=dict(os.environ, MT_ROOT=str(root), PYTHONUTF8="1"),
                                capture_output=True)
        self.assertNotIn(b"Traceback", result.stderr)
        return result

    def test_frozen_and_active_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frozen = root / ".review/frozen"
            frozen.mkdir(parents=True)
            for folder in (root, frozen):
                (folder / "main.tex").write_text(r"\label{t}", encoding="utf8")
            self.assertEqual(0, self.invoke(root, "audit_latex.py", ".").returncode)
            (root / "other.tex").write_text(r"\label{t}", encoding="utf8")
            self.assertNotEqual(0, self.invoke(root, "audit_latex.py", ".").returncode)

    def test_exact_number_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.aux").write_text(r"\newlabel{t}{{1.2}{1}}", encoding="utf8")
            path = root / "part1.tex"
            src = r"""\begin{theorem}\label{t}
A
\end{theorem}
定理 1.2.3 定理 1.23.4 定理 1.2a
\hyperref[t]{定理 1.2} \href{url}{\textbf{
定理 1.2}} % 定理 1.2
见定理 1.2.
""".replace("\n", "\r\n").encode("utf8")
            path.write_bytes(src)
            expected = src.replace("见定理 1.2.".encode(), r"见\thmref{t}.".encode())
            for args in ([], ["--apply"], ["--apply"]):
                self.assertEqual(0, self.invoke(root, "convert_hardrefs.py", *args).returncode)
                self.assertEqual(expected if args else src, path.read_bytes())
