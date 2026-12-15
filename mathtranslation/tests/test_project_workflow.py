import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from book_project import project, aux_tree
from book_build import audit_log_text
from reference_plan import plan, apply_review


class ProjectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name).resolve()
        self.entry = self.d / "main.tex"
        self.entry.write_text(r"""\documentclass{local}
% \input{old}
\chapter{A}\input{a}\include{b}
\chapter{B}\input{c}
""", encoding="utf8")
        self.cls = self.d / "local.cls"
        self.cls.write_text("% style")
        (self.d / "old.tex").write_text("ignore")
        (self.d / "a.tex").write_text(r"\begin{theorem}\label{t}\end{theorem}")
        (self.d / "b.tex").write_bytes(("\ufeff" + r"""定理 1.2 定理 1.2.3 见 1.2
\hyperref[t]{定理 1.2} $定理 1.2$ \(定理 1.2\) % 定理 1.2
\verb|定理 1.2| \cite[定理 1.2]{foo}
""").replace("\n", "\r\n").encode())
        (self.d / "c.tex").write_text(r"\begin{theorem}\label{u}\end{theorem} 定理 1.2", encoding="utf8")
        (self.d / "main.aux").write_text("\\@input{sub.aux}\n\\newlabel{u}{{1.2}{3}}")
        (self.d / "sub.aux").write_text(r"\newlabel{t}{{1.2}{2}}")

    def test_recorder_and_cycle(self):
        fls = self.d / "main.fls"
        fls.write_text("INPUT main.tex\nINPUT b.tex\n")
        self.assertEqual([p.name for p in project(self.entry, fls)[0]], ["main.tex", "b.tex"])
        self.assertEqual(len(aux_tree(self.d / "main.aux")[1]), 2)
        self.entry.write_text(r"\input{main}")
        self.assertTrue(project(self.entry)[2])

    def test_partial_and_outdated(self):
        self.entry.write_text(r"\includeonly{a}\include{a}")
        self.assertIn("includeonly", project(self.entry)[2][0])
        import os
        os.utime(self.d / "main.aux", (1, 1))
        self.entry.write_text(r"\input{a}")
        with self.assertRaisesRegex(ValueError, "newer"):
            plan(self.entry, None, False, None)

    def test_reject_ambiguous_approval(self):
        current = plan(self.entry, None, False, None)
        saved = json.loads(json.dumps(current))
        saved["rows"][1]["approved"] = True
        with self.assertRaisesRegex(ValueError, "unresolved"):
            apply_review(current, saved, self.d)

    def test_plan_and_backup(self):
        def current():
            return plan(self.entry, None, False, None)
        saved = json.loads(json.dumps(current()))
        self.assertEqual([r["label"] for r in saved["rows"]], ["t", None, "u"])
        self.assertEqual([r["label"] for r in plan(self.entry, None, True, None)["rows"]], ["t"])
        saved["rows"][0]["approved"] = True
        p = self.d / "b.tex"
        raw = p.read_bytes()
        apply_review(current(), saved, self.d)
        self.assertEqual(p.read_bytes(), raw.replace(b"1.2", rb"\ref{t}", 1))
        self.assertEqual(next(self.d.glob(".review/frozen/*/b.tex")).read_bytes(), raw)

    def test_collision_and_stale(self):
        saved = plan(self.entry, None, False, None)
        (self.d / "a.tex").write_text(r"\begin{theorem}\label{t}\label{v}\end{theorem}")
        (self.d / "sub.aux").write_text("\\newlabel{t}{{1.2}{2}}\n\\newlabel{v}{{1.2}{2}}")
        (self.d / "main.aux").touch()
        current = plan(self.entry, None, False, None)
        self.assertIsNone(current["rows"][0]["label"])
        saved["rows"][0]["approved"] = True
        with self.assertRaises(ValueError):
            apply_review(current, saved, self.d)

    def test_overfull_multiset(self):
        old = "Overfull \\vbox (3pt too high)\n"
        self.assertFalse(audit_log_text(old, baseline=old)[1])
        self.assertTrue(audit_log_text(old * 2, baseline=old)[1])
        self.assertTrue(audit_log_text("! error", baseline="! error")[1])

    def test_ledger(self):
        def call(args, code=0):
            p = subprocess.run([sys.executable, SCRIPTS / "review_ledger.py", *args.split(),
                                "--ledger-dir", "ledger"], cwd=self.d, capture_output=True)
            self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        for name in ("source.pdf", "book.pdf", "proof.png"):
            (self.d / name).write_bytes(b"fixture")
        report = "report --require-complete --output resume.md"
        call("init --source source.pdf --translation book.pdf --entry main.tex --source-page-count 1 --translation-page-count 1")
        call(report, 1)
        call("add-unit --unit-id u --source-page 1 --kind theorem --translation-tex-file a.tex")
        call("mark-page --page 1 --source-inventory-status inventoried --translation-inventory-status inventoried --challenge-status reviewed")
        call("mark-unit --unit-id u --semantic-status matched --pdf-status verified --output-physical-page 1 --evidence-path proof.png")
        call(report)
        self.cls.write_text("change")
        call(report, 1)
        self.cls.write_text("% style")
        (self.d / "proof.png").write_bytes(b"different")
        call(report, 1)
        (self.d / "proof.png").write_bytes(b"fixture")
        call("snapshot --name T1 --translation book.pdf --translation-page-count 1")
        call(report, 1)
        self.assertIn("older snapshot", (self.d / "resume.md").read_text("utf8"))
