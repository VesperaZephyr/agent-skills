from __future__ import annotations

import importlib.util
import py_compile
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).parents[1]
PERSONAL_PATH_RE = re.compile(
    r"C:[/\\]Users[/\\]asus|F:[/\\]大学|[/\\]\.qoder[/\\]|[/\\]\.workbuddy[/\\]",
    re.I,
)


def load_module(rel_path: str):
    path = SKILL_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class MathPdfBookmarkTests(unittest.TestCase):
    def test_no_hardcoded_personal_paths_anywhere(self) -> None:
        for ext in ("*.py", "*.md"):
            for p in sorted(SKILL_ROOT.rglob(ext)):
                if "__pycache__" in p.parts or "tests" in p.parts:
                    continue
                txt = p.read_text(encoding="utf-8", errors="replace")
                m = PERSONAL_PATH_RE.search(txt)
                self.assertIsNone(
                    m, f"Personal path leaked in {p.relative_to(SKILL_ROOT)}: {m.group(0) if m else ''}"
                )

    def test_all_python_scripts_compile_and_support_help(self) -> None:
        scripts = sorted(
            p
            for p in SKILL_ROOT.rglob("*.py")
            if "__pycache__" not in p.parts and "tests" not in p.parts
        )
        self.assertGreaterEqual(len(scripts), 40)
        for sp in scripts:
            with self.subTest(script=sp.relative_to(SKILL_ROOT).as_posix()):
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

    def test_bm_quality_and_pdf_integrity_on_synthetic_pdfs(self) -> None:
        import pymupdf

        bmq = load_module("references/bm_quality.py")
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "empty.pdf"
            doc = pymupdf.open()
            pg = doc.new_page()
            pg.insert_text((72, 100), "Chapter 1 Introduction")
            doc.save(p1)
            doc.close()

            r_empty = bmq.audit(str(p1))
            self.assertEqual(bmq.verdict(r_empty), "EMPTY")

            p2 = Path(tmp) / "copy.pdf"
            p2.write_bytes(p1.read_bytes())
            res_same = subprocess.run(
                [sys.executable, str(SKILL_ROOT / "references" / "pdf_integrity.py"), "--base", str(p1), "--new", str(p2)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
                check=False,
            )
            self.assertEqual(res_same.returncode, 0, res_same.stdout + res_same.stderr)

            p3 = Path(tmp) / "diff.pdf"
            doc3 = pymupdf.open(p1)
            doc3[0].insert_text((72, 140), "Altered body text")
            doc3.save(p3)
            doc3.close()
            res_diff = subprocess.run(
                [sys.executable, str(SKILL_ROOT / "references" / "pdf_integrity.py"), "--base", str(p1), "--new", str(p3)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
                check=False,
            )
            self.assertNotEqual(res_diff.returncode, 0)


if __name__ == "__main__":
    unittest.main()
