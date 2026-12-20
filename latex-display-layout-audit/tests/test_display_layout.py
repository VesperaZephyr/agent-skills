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


HYPHEN = load("fix_hyphen_spacing.py")
SCAN = load("scan_layout_oddities.py")


class DisplayLayoutTests(unittest.TestCase):
    def test_fix_hyphen_handles_lf_crlf_multiple_and_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ch = Path(tmp) / "chapters"
            ch.mkdir()
            lf_file = ch / "ch01.tex"
            lf_file.write_bytes(
                (
                    r"\text{Hilbert - Schmidt and self - adjoint}" "\n"
                    r"% \text{comment - hyphen should stay}" "\n"
                    r"x \\% \text{after - linebreak comment}" "\n"
                ).encode("utf-8")
            )
            crlf_file = ch / "ch02.tex"
            crlf_file.write_bytes(
                r"\text{quasi - compact}".encode("utf-8") + b"\r\n"
            )
            # Dry run leaves disk unchanged
            self.assertEqual(HYPHEN.main([str(ch)]), 0)
            self.assertIn(b"Hilbert - Schmidt", lf_file.read_bytes())

            # Apply updates both LF and CRLF while preserving each EOL
            self.assertEqual(HYPHEN.main([str(ch), "--apply"]), 0)
            lf_out = lf_file.read_bytes()
            self.assertNotIn(b"\r\n", lf_out)
            self.assertIn(b"Hilbert-Schmidt and self-adjoint", lf_out)
            self.assertIn(b"comment - hyphen should stay", lf_out)
            self.assertIn(b"after - linebreak comment", lf_out)

            crlf_out = crlf_file.read_bytes()
            self.assertTrue(crlf_out.endswith(b"\r\n"))
            self.assertIn(b"quasi-compact", crlf_out)

    def test_scan_layout_oddities_detects_nested_and_ignores_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ch = Path(tmp) / "chapters"
            ch.mkdir()
            (ch / "ch01.tex").write_text(
                "% \\begin{align}\n"
                "\\begin{align}\n"
                "&\\quad \\begin{gathered} a \\\\ b \\end{gathered} \\notag \\\\\n"
                "c &= d \\notag\n"
                "\\end{align}\n",
                encoding="utf-8",
            )
            nested, unnumbered = SCAN.scan_dir(ch)
            self.assertEqual(len(nested), 1)
            self.assertEqual(nested[0][2], "gathered")
            self.assertEqual(nested[0][3], "align")
            self.assertEqual(len(unnumbered), 1)

    def test_scan_stacked_and_ignores_verbatim(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ch = Path(tmp) / "chapters"
            sub = ch / "part1"
            sub.mkdir(parents=True)
            (sub / "ch02.tex").write_text(
                "\\[a=b\\]\n\\[c=d\\]\n"
                "\\begin{verbatim}\n\\[x\\]\n\\[y\\]\n\\end{verbatim}\n"
                "$$e=f$$\n\n$$g=h$$\n",
                encoding="utf-8",
            )
            stacked = SCAN.scan_stacked(ch)
            self.assertEqual(len(stacked), 2)
            self.assertEqual(stacked[0][0], "part1/ch02.tex")
            self.assertEqual(stacked[0][2], 2)


if __name__ == "__main__":
    unittest.main()
