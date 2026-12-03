import unittest
from logo_positions import corner_schedule, corner_overlay, CORNERS, INTERVAL
class LogoPositions(unittest.TestCase):
    def test_four_corners(self):
        seq=corner_schedule('2026-12-03')
        self.assertEqual(len(seq),32)
        for i in range(0,len(seq),4):
            self.assertEqual(set(seq[i:i+4]),set(CORNERS))
        self.assertTrue(all(a!=b for a,b in zip(seq,seq[1:])))
    def test_per_edition(self):
        self.assertEqual(corner_schedule('2026-12-03'),corner_schedule('2026-12-03'))
        self.assertNotEqual(corner_schedule('2026-12-03'),corner_schedule('2026-12-04'))
    def test_discrete_expression(self):
        expr=corner_overlay('2026-12-03')
        self.assertIn('floor(t/20)',expr)
        self.assertNotIn('clip(',expr)
        self.assertEqual(INTERVAL,20)
