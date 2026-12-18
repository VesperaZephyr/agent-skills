"""Synthetic geometry checks and optional hash-bound Bosch third-edition regression."""
import unittest
import sys
import hashlib
import os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scripts'))
import check_matrix_fences as tool

class FenceTests(unittest.TestCase):
    def test_unicode_and_adobe(self):
        for seq in ('⎛⎝⎞⎠','\uf8eb\uf8ed\uf8f6\uf8f8'):
            data=[(tool.PARTS[c],tool.f.Rect(x,y,x+3,y+8))
                  for c,(x,y) in zip(seq,[(0,1),(0,9),(30,1),(30,9)])]
            pairs,missing=tool._pair(data[::-1])
            self.assertFalse(missing)
            self.assertEqual(tool.coords(pairs[0][1]),[0,1,33,17])
            self.assertTrue(tool._pair(data[:-1])[1])
    def test_nested(self):
        parts=[(k+'single',tool.f.Rect(x,0,x+1,20))
               for k,x in zip('LLRR',[0,5,15,20])]
        boxes,missing=tool._pair(parts[::-1])
        self.assertFalse(missing)
        self.assertEqual([r.width for _,r in boxes],[11,21])
    def test_gap(self):
        a,b,c=[('segmented',tool.f.Rect(*t)) for t in
               [(0,0,15,30),(1,30.5,18,61),(16,0,33,30)]]
        self.assertEqual([v[:2] for v in tool._clearances([a,b],2)],[['vertical',.5]])
        self.assertEqual([v[:2] for v in tool._clearances([a,c],2)],[['horizontal',1]])
        self.assertFalse(list(tool._clearances([a,b],.5)))
    @unittest.skipUnless(os.getenv('BOSCH_R3_PDF'),'Set BOSCH_R3_PDF to original R3 PDF')
    def test_bosch(self):
        p=Path(os.environ['BOSCH_R3_PDF'])
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),
            '8cbd0ce9a5e66d68ac68eed6dcad3884ee7859f32ebfb0c1683f76f6f92b9ff5')
        with tool.f.open(p) as d:
            rows=[tool.inspect(page) for page in d]
        self.assertEqual(sum(r['kinds'].count('segmented') for r in rows),336)
        self.assertEqual(sum(r['kinds'].count('single') for r in rows),241)
        self.assertEqual(sum(r['unmatched'] for r in rows),0)
        self.assertEqual([r['page'] for r in rows if r['near']],[123,139,234])
        self.assertAlmostEqual(rows[303]['boxes'][0][3],379.08,places=1)

if __name__=='__main__':
    unittest.main()
