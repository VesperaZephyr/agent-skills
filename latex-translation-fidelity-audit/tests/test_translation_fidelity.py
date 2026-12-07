from __future__ import annotations

import importlib.util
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


FRAK = load("fraktur_audit.py")
CLUST = load("math_cluster_audit.py")
OP = load("operator_macro_scan.py")
ENG = load("residual_english_scan.py")


class TranslationFidelityTests(unittest.TestCase):
    def test_fraktur_and_math_cluster_helpers(self) -> None:
        self.assertEqual(FRAK.counts(r"\mathfrak{p} + \mathfrak{q} + \mathfrak{p}"), {"p": 2, "q": 1})
        c1 = CLUST.clusters_of(r"Let $\mathbb{Q}_p$ be the field.")
        c2 = CLUST.clusters_of(r"设 $\Q_p$ 为该域.")
        self.assertEqual(c1, c2)

    def test_operator_macro_and_residual_english_scans(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ch01.tex"
            p.write_text(
                r"由 $\operatorname{Fr}$ 与 $\operatorname{Hom}(A,B)$ 得." "\n"
                r"50\% 参见 Theorem 1.2." "\n"
                r"% Theorem 9.9 in comment should be ignored." "\n"
                r"文献 \emph{Proof of Fermat's Last Theorem} 见注." "\n",
                encoding="utf-8",
            )
            inv, errs = OP.scan_target(str(p))
            self.assertEqual(inv, {"Fr": 1, "Hom": 1})
            self.assertEqual(len(errs), 1)
            self.assertEqual(OP.main([str(p)]), 1)

            hits = ENG.scan_target(str(p))
            self.assertEqual(len(hits), 1)
            self.assertIn("Theorem 1.2", hits[0][2])

    def test_all_scripts_support_help(self) -> None:
        for script in sorted(SCRIPTS.glob("*.py")):
            with self.subTest(script=script.name):
                res = subprocess.run(
                    [sys.executable, str(script), "--help"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
    unittest.main()
