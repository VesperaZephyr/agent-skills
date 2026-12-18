import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from review_explicit_tags import inspect_source
from analysis_review import analysis_notes, box_report
from book_build import audit_log_text
from audit_latex import LOG_PATTERNS


class AnalysisTests(unittest.TestCase):
    def test_duplicate_with_one_label(self):
        src=r'\begin{align}&\tag{1.2.1}x\\ &y\notag\\ &z\tag{1.2.1}\label{eq:1.2.1}\end{align}'
        self.assertIn('expected 1.2.2',inspect_source(src,'c',{'1.2.1':'1.2.1'})[1][0])

    def test_mixed(self):
        src=r'\begin{align}x&=y\\&=z\tag{1.2.1}\label{eq:1.2.1}\end{align}'
        issues=inspect_source(src,'c',{'1.2.1':'1.2.3'})[1]
        self.assertEqual(len(issues),2)
        self.assertIn('implicit',issues[0])
        self.assertIn('AUX',issues[1])

    def test_nested(self):
        src=r'\begin{align}x&=\begin{aligned}a\\b\end{aligned}\notag\\&=\sum_{\substack{a\\b}}x\tag{1.2.1}\end{align}'
        self.assertEqual(inspect_source(src,'c',{})[1],[])

    def test_layout(self):
        src='由此得\n\n\\[x\\]\n\n其中作用素'
        self.assertEqual(len(list(analysis_notes(src))),2)
        self.assertEqual(len(list(analysis_notes(src,True))),3)

    def test_log(self):
        log='(./c1s2.tex\nOverfull \\hbox (21.5pt too wide) at lines 15--16\n)'
        self.assertIn('>20pt 21.5pt log:2 estimated ./c1s2.tex:15--16',list(box_report(log)))
        self.assertTrue(any(p.search(log.splitlines()[1]) for _,p in LOG_PATTERNS))
        self.assertTrue(audit_log_text(r'Underfull \vbox (badness 10000)',True)[1])
        self.assertFalse(audit_log_text(r'Underfull \vbox (badness 1200)')[1])


    def test_empty_alignment_row(self):
        text=r'\begin{align*}a&=b\\&\qquad\\&\leq c\end{align*}'
        self.assertIn('empty alignment row',list(analysis_notes(text))[0][1])

    def test_split_condition(self):
        text=r'\begin{align*}f(w)&=I\quad(\eta\\&\quad>y_0),\qquad (1)\end{align*}'
        self.assertIn('condition split',list(analysis_notes(text))[0][1])
