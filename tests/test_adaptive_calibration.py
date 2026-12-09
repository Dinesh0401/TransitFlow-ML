import unittest
from transitflow.adaptive_calibration import bucket,fit_radii,bounds
def feature(age):
    return (40,-73,5,age,30,12)
class CalibrationTests(unittest.TestCase):
    def test_age_and_crossing(self):
        self.assertEqual(bucket(feature(30)),"fresh_30")
        self.assertEqual(bucket(feature(31)),"age_60")
        self.assertEqual(bounds(feature(90),20,10,{},5),(5,25))
    def test_worst_cohort_and_sparse_fallback(self):
        rows={"clean":[(feature(10),2)]*100+[(feature(90),1)],
              "delay":[(feature(10),4)]*100+[(feature(90),20)]}
        radii,fallback=fit_radii(rows)
        self.assertEqual(radii["fresh_30"],4)
        self.assertEqual(radii["age_120"],fallback)
