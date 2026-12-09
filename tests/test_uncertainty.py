import unittest
from transitflow.uncertainty import calibrate, assess

class UncertaintyTests(unittest.TestCase):
    def test_finite_sample_rank(self):
        self.assertEqual(calibrate(list(range(10)),[0]*10,.1),9)
    def test_small_calibration_rejected(self):
        with self.assertRaises(ValueError):
            calibrate([1,2],[1,2],.1)
    def test_coverage_and_nonnegative_interval(self):
        result=assess([0,8,20],[1,5,5],3)
        self.assertAlmostEqual(result["empirical_coverage"],2/3)
        self.assertAlmostEqual(result["mean_width_m"],16/3)
    def test_invalid_inputs(self):
        for target in ([float("nan")],[-1]):
            with self.assertRaises(ValueError):
                calibrate(target,[0])
