import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from figure_readability import suggest

class ReadabilityTests(unittest.TestCase):
    def test_outlined(self):
        self.assertEqual(suggest([],90,55,150,180,7)['decision'],'inspect_raster_or_outlines')
    def test_limits(self):
        self.assertEqual(suggest([4],100,150,160,180,7)['trial_width_mm'],120)
        self.assertEqual(suggest([4],120,45,150,180,7)['trial_width_mm'],150)
        self.assertEqual(suggest([4],100,45,150,180,7,121)['trial_width_mm'],110)
    def test_normal(self):
        self.assertEqual(suggest([3,8,9],100,55,150,180,7)['decision'],'keep_candidate')
    def test_never_shrink(self):
        self.assertEqual(suggest([4],100,55,150,180,7,90)['trial_width_mm'],100)
    def test_low_ppi_flags(self):
        r=suggest([8],100,100,150,200,6.5,80)
        self.assertEqual(r['decision'],'inspect_low_ppi')
        self.assertEqual(r['ppi_flag'],'low_ppi')
        r2=suggest([],100,100,150,200,6.5,80)
        self.assertEqual(r2['decision'],'inspect_raster_or_outlines')
        self.assertEqual(r2['trial_ppi'],80.0)
        self.assertEqual(r2['ppi_flag'],'low_ppi')
        r3=suggest([5],100,100,150,200,6.5,115)
        self.assertEqual(r3['ppi_flag'],'ppi_limited')
