import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_latex import audit
from display_review import scan, verify


class DisplayReview(unittest.TestCase):
    def test_milne_27_6(self):
        rows = [r"Z(X,t)&=A&&\text{(definition)}", r"&=B&&\text{(27.3)}",
                r"&=C&&\text{(reorder)}", r"&=D&&\text{(27.5)}"]
        bad = "% spacing\n\n".join(r"\[" + r.replace("&", "") + r"\]" for r in rows)
        good = r"\begin{align*}" + r"\\".join(rows) + r"\end{align*}"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "main.tex")
            for cls in ("AJbook", "book", "MathTranslations"):
                for formula in (bad, good):
                    path.write_text(r"\documentclass{" + cls + r"}\begin{document}"
                                    + formula + r"\end{document}", encoding="utf8")
                    errors, warnings = audit(path)
                    self.assertFalse(errors)
                    if formula == bad:
                        self.assertEqual(len(warnings), 1)
                        self.assertIn("3 boundaries", warnings[0])
                    else:
                        self.assertFalse(warnings)

    def test_mixed(self):
        groups = list(scan(r"""\[a\] % \[x\]
            \begin{equation*}b\end{equation*}
            \begin{gtmeq}c\label{c}\end{gtmeq}"""))
        self.assertEqual(len(groups), 1)
        self.assertIn("2 boundaries", groups[0][2][0])

    def test_candidates(self):
        for text in (r"\[=b\]", r"\[\parallel\]", r"\begin{align}a=b\\c=d\end{align}",
                     r"\begin{align*}a&=b\\&\quad c=d\end{align*}"):
            self.assertTrue(list(scan(text))[0][2])

    def test_legitimate(self):
        for text in (r"\[a\] and \[b\]", r"\begin{gather*}a=b\\c=d\end{gather*}",
                     r"\begin{align*}&0\to A\\&\qquad\to\bigoplus_{r+s=m} B\end{align*}",
                     r"\begin{aligned}a&=b\\&\quad+c\end{aligned}",
                     r"\verb|\[=a\]| % \[=b\]"):
            self.assertFalse(any(g[2] for g in scan(text)))

    def test_signoff(self):
        keys = [["sec27.tex", "139-144", "multiline", "digest", "pdf"]]
        ok = keys[0] + ["156", "172", "align*", "150", "393", "checked", "verified", ""]
        verify(keys, [ok])
        for rows in ([], [ok, ok], [ok[:-2]+["exception", ""]], [ok[:4]+["old"]+ok[5:]],
                     [ok[:-3]+["pending", "verified", ""]]):
            with self.assertRaises(ValueError):
                verify(keys, rows)

class FortneyReview(unittest.TestCase):
    def test_substack_rows(self):
        good=r'\begin{align*}a&=b\\c&=\sum_{\substack{i=1\\i<j}}x_i\end{align*}'
        self.assertFalse(list(scan(good))[0][2])
        self.assertIn("missing alignment tab",list(scan(good.replace("a&=","a=")))[0][2])

    def test_reference_or_form(self):
        with tempfile.TemporaryDirectory() as name:
            p=Path(name)/'main.tex'
            p.write_text('定义 1-形式. 参见定义 1.2. 定义 2-形式. 参见定义 1.',encoding='utf8')
            warnings=audit(p)[1]
            self.assertEqual(2,sum("possible hard-coded reference" in w for w in warnings))

class HarmonicReview(unittest.TestCase):
    def test_hanging_chain(self):
        text=r"\begin{align*}&A\\&\quad\subset B\\&\quad=C\end{align*}"
        self.assertFalse(list(scan(text))[0][2])
        self.assertIn("inconsistent relation indentation",list(scan(text.replace(r"\quad=","=")))[0][2])

    def test_orphan(self):
        text=r"\begin{align*}&\int_{-\infty}^{\infty}\\&\quad f(x)\,dx\end{align*}"
        self.assertIn("isolated large operator",list(scan(text))[0][2])

    def test_linked_part(self):
        with tempfile.TemporaryDirectory() as name:
            p=Path(name)/'main.tex'
            p.write_text(r'命题~\ref{prop:4.6.2} (1) 与命题 (2)', encoding='utf8')
            self.assertEqual(1,sum('hard-coded reference' in w for w in audit(p)[1]))

    def test_extended_display_coverage(self):
        for text in (
            "\\begin{align*}\nA &= \\begin{pmatrix} 1 \\\\ 2 \\end{pmatrix} \\\\\nB = C\n\\end{align*}",
            "\\[\n\\begin{aligned}\nA &= B \\\\\nC = D\n\\end{aligned}.\n\\]",
            "\\[\n\\begin{aligned}[t]\nA &= B \\\\\nC = D\n\\end{aligned}\n\\]",
            "\\begin{alignat*}{2}\nA &= B \\\\\nC = D\n\\end{alignat*}",
            "\\begin{flalign*}\nA &= B \\\\\nC = D\n\\end{flalign*}",
        ):
            self.assertIn("missing alignment tab", list(scan(text))[0][2])
        self.assertIn("consecutive display-math (1 boundaries)", list(scan("$$A = B$$\n$$C = D$$"))[0][2])
