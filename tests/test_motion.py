import unittest
import numpy as np
from motion import choose_ranges,SIZE
class TestMotion(unittest.TestCase):
    def test_static_opening_skipped(self):
        a=np.full((100,SIZE),60,dtype=np.uint8)
        a[20:]=np.arange(80,dtype=np.uint8)[:,None]+70
        r=choose_ranges(a,10)
        self.assertGreaterEqual(r[0]['start'],8)
        self.assertAlmostEqual(sum(x['seconds'] for x in r),10)
    def test_static_rejected(self):
        with self.assertRaises(ValueError):choose_ranges(np.full((100,SIZE),60),10)
    def test_black_rejected(self):
        with self.assertRaises(ValueError):choose_ranges(np.zeros((100,SIZE)),10)
    def test_disjoint_ranges(self):
        a=np.zeros((150,SIZE),dtype=np.uint8)
        for start in (0,40,80,120):
            a[start:start+15]=np.arange(15,dtype=np.uint8)[:,None]+70
        r=choose_ranges(a,10)
        self.assertGreater(len(r),1)
        self.assertAlmostEqual(sum(x['seconds'] for x in r),10)
        for x,y in zip(r,r[1:]):self.assertLessEqual(x['start']+x['seconds'],y['start'])
if __name__=='__main__':unittest.main()
