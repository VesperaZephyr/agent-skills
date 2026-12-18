import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from probe_display_widths import candidates,top_rows,local_width

class WidthTests(unittest.TestCase):
    def test_shuffle(self):
        s=r'\begin{align*}&=\sum_{\substack{i\\ j}}a_i\\&\qquad\cdot\sum_j b_j\\&\,\cdot c\\&=d\end{align*}'
        r,=candidates(s)
        self.assertEqual((r['first'],r['last']),(1,3))
        self.assertIn(r'i\\ j',r['rhs'])
        self.assertEqual(r['rhs'].count(r'\cdot'),2)

    def test_box(self):
        self.assertEqual(local_width(r'\fbox{\parbox{0.86\textwidth}{\centering '),.86)
        self.assertEqual(local_width(r'\parbox{.8\linewidth}{x}'),1)
    def test_preserve(self):
        for s in [r'a&=b\\&=c',r'a&=b\\&\quad+\label{eq:c}c',r'a&=b&&x\\&+c&&y',r'a&=b,\\&+c']:
            self.assertFalse(list(candidates(r'\begin{align*}'+s+r'\end{align*}')))
    def test_sum(self):
        r,=candidates(r'\begin{align*}x&=y\\&\quad+a\\&\qquad+b\end{align*}')
        self.assertEqual(r['proposed'],'x&=y +a +b')
